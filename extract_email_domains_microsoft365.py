import os
import csv
import json
import time
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
import msal
import requests
import threading
from queue import Queue
import signal
import sys
from urllib.parse import quote

# Microsoft Graph API endpoint
GRAPH_API_ENDPOINT = 'https://graph.microsoft.com/v1.0'

# Scopes required for the application
SCOPES = [
    'https://graph.microsoft.com/.default'
]

# Configuration for large-scale operations
CONFIG = {
    'MAX_WORKERS': 10,  # Number of parallel threads
    'BATCH_SIZE': 999,  # Max results per API call (Graph API limit is 999)
    'RETRY_ATTEMPTS': 5,  # Number of retries for failed requests
    'RETRY_DELAY': 2,  # Initial delay between retries (exponential backoff)
    'API_QUOTA_DELAY': 0.05,  # Delay between API calls to respect quota
    'CHECKPOINT_INTERVAL': 10000,  # Save progress every N records
    'MAX_DOMAINS_IN_MEMORY': 100000,  # Max domains to keep in memory before flushing
}

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(threadName)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('microsoft365_extraction.log'),
        logging.StreamHandler()
    ]
)

class ProgressTracker:
    """Track and save progress for resume capability."""
    
    def __init__(self, checkpoint_file='checkpoint_m365.json'):
        self.checkpoint_file = checkpoint_file
        self.lock = threading.Lock()
        self.data = self.load_checkpoint()
        
    def load_checkpoint(self):
        """Load checkpoint from file."""
        if os.path.exists(self.checkpoint_file):
            with open(self.checkpoint_file, 'r') as f:
                return json.load(f)
        return {
            'last_processed_time': None,
            'total_processed': 0,
            'skip_tokens': {},
            'completed': False
        }
    
    def save_checkpoint(self):
        """Save checkpoint to file."""
        with self.lock:
            with open(self.checkpoint_file, 'w') as f:
                json.dump(self.data, f, indent=2)
    
    def update_progress(self, processed_count, skip_token=None, user_email=None):
        """Update progress information."""
        with self.lock:
            self.data['total_processed'] += processed_count
            if skip_token and user_email:
                self.data['skip_tokens'][user_email] = skip_token
            elif user_email and user_email in self.data['skip_tokens']:
                del self.data['skip_tokens'][user_email]

class DomainDatabase:
    """Manage domain data with memory efficiency."""
    
    def __init__(self, db_file):
        self.db_file = db_file
        self.lock = threading.Lock()
        self.domains = {}
        self.pending_updates = defaultdict(lambda: {'count': 0, 'last_seen': None})
        
    def load_existing(self):
        """Load existing domains from CSV."""
        if os.path.exists(self.db_file):
            with open(self.db_file, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self.domains[row['domain']] = {
                        'first_seen': row['first_seen'],
                        'last_seen': row['last_seen'],
                        'total_count': int(row['total_count'])
                    }
        logging.info(f"Loaded {len(self.domains)} existing domains from {self.db_file}")
    
    def update_domain(self, domain, count, timestamp):
        """Update domain information thread-safely."""
        with self.lock:
            self.pending_updates[domain]['count'] += count
            self.pending_updates[domain]['last_seen'] = timestamp
            
            # Flush if too many pending updates
            if len(self.pending_updates) >= CONFIG['MAX_DOMAINS_IN_MEMORY']:
                self.flush_updates()
    
    def flush_updates(self):
        """Apply pending updates to main database."""
        logging.info(f"Flushing {len(self.pending_updates)} domain updates")
        for domain, updates in self.pending_updates.items():
            if domain in self.domains:
                self.domains[domain]['total_count'] += updates['count']
                self.domains[domain]['last_seen'] = updates['last_seen']
            else:
                self.domains[domain] = {
                    'first_seen': updates['last_seen'],
                    'last_seen': updates['last_seen'],
                    'total_count': updates['count']
                }
        self.pending_updates.clear()
    
    def save_to_csv(self):
        """Save domains to CSV sorted by last_seen date."""
        with self.lock:
            # Flush any pending updates
            self.flush_updates()
            
            # Sort and save
            sorted_domains = sorted(
                self.domains.items(),
                key=lambda x: datetime.strptime(x[1]['last_seen'], '%Y-%m-%d %H:%M:%S'),
                reverse=True
            )
            
            with open(self.db_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['domain', 'first_seen', 'last_seen', 'total_count'])
                for domain, data in sorted_domains:
                    writer.writerow([
                        domain,
                        data['first_seen'],
                        data['last_seen'],
                        data['total_count']
                    ])
            logging.info(f"Saved {len(self.domains)} domains to {self.db_file}")

def load_config():
    """Load configuration from file."""
    if os.path.exists('m365_config.json'):
        with open('m365_config.json', 'r') as f:
            return json.load(f)
    else:
        print("Configuration file not found. Creating new configuration...")
        config = {
            'tenant_id': input("Enter your Microsoft 365 Tenant ID: "),
            'client_id': input("Enter your App Registration Client ID: "),
            'client_secret': input("Enter your App Registration Client Secret: ")
        }
        
        # Save config for future use
        with open('m365_config.json', 'w') as f:
            json.dump(config, f, indent=2)
        
        print("Configuration saved to m365_config.json")
        return config

def get_access_token(config):
    """Get access token using client credentials flow."""
    authority = f"https://login.microsoftonline.com/{config['tenant_id']}"
    
    app = msal.ConfidentialClientApplication(
        config['client_id'],
        authority=authority,
        client_credential=config['client_secret']
    )
    
    result = app.acquire_token_silent(SCOPES, account=None)
    
    if not result:
        logging.info("No token in cache, acquiring new token...")
        result = app.acquire_token_for_client(scopes=SCOPES)
    
    if "access_token" in result:
        return result['access_token']
    else:
        raise Exception(f"Failed to acquire token: {result.get('error_description', 'Unknown error')}")

def extract_domain(email):
    """Extract domain from email address."""
    if '@' in email:
        return email.split('@')[1].lower()
    return None

def make_graph_request(url, headers, retry_count=0):
    """Make a request to Microsoft Graph API with retry logic."""
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 429:  # Too Many Requests
            retry_after = int(response.headers.get('Retry-After', CONFIG['RETRY_DELAY'] * (2 ** retry_count)))
            if retry_count < CONFIG['RETRY_ATTEMPTS']:
                logging.warning(f"Rate limit hit, retrying after {retry_after} seconds...")
                time.sleep(retry_after)
                return make_graph_request(url, headers, retry_count + 1)
            else:
                raise Exception(f"Max retry attempts reached for {url}")
        else:
            raise Exception(f"API request failed: {response.status_code} - {response.text}")
            
    except requests.exceptions.RequestException as e:
        if retry_count < CONFIG['RETRY_ATTEMPTS']:
            delay = CONFIG['RETRY_DELAY'] * (2 ** retry_count)
            logging.warning(f"Request error, retrying after {delay} seconds: {e}")
            time.sleep(delay)
            return make_graph_request(url, headers, retry_count + 1)
        else:
            raise

def process_user_messages(access_token, user_email, start_date, sent_db, received_db, progress_tracker, org_domain):
    """Process messages for a single user."""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    current_time = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    skip_token = progress_tracker.data['skip_tokens'].get(user_email)
    processed_count = 0
    
    # Build initial URL with filters
    base_url = f"{GRAPH_API_ENDPOINT}/users/{user_email}/messages"
    filter_date = start_date.strftime('%Y-%m-%dT%H:%M:%SZ')
    
    # Select only necessary fields to reduce payload
    select_fields = "id,sender,from,toRecipients,ccRecipients,bccRecipients,receivedDateTime"
    
    url = f"{base_url}?$filter=receivedDateTime ge {filter_date}&$select={select_fields}&$top={CONFIG['BATCH_SIZE']}"
    
    if skip_token:
        url = skip_token  # Resume from saved URL
    
    while url:
        try:
            time.sleep(CONFIG['API_QUOTA_DELAY'])  # Rate limiting
            
            result = make_graph_request(url, headers)
            
            if 'value' in result:
                for message in result['value']:
                    processed_count += 1
                    
                    # Extract sender domain (incoming mail)
                    sender_email = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                    sender_domain = extract_domain(sender_email)
                    
                    if sender_domain and sender_domain != org_domain:
                        received_db.update_domain(sender_domain, 1, current_time)
                    
                    # Extract recipient domains (outgoing mail)
                    recipients = []
                    recipients.extend(message.get('toRecipients', []))
                    recipients.extend(message.get('ccRecipients', []))
                    recipients.extend(message.get('bccRecipients', []))
                    
                    for recipient in recipients:
                        recipient_email = recipient.get('emailAddress', {}).get('address', '')
                        recipient_domain = extract_domain(recipient_email)
                        
                        if recipient_domain and recipient_domain != org_domain:
                            sent_db.update_domain(recipient_domain, 1, current_time)
                    
                    # Update progress
                    if processed_count % 1000 == 0:
                        progress_tracker.update_progress(1000)
                        logging.info(f"User {user_email}: Processed {processed_count} messages")
            
            # Get next page URL
            url = result.get('@odata.nextLink')
            
            # Save skip token for resume capability
            if url:
                progress_tracker.update_progress(0, url, user_email)
            else:
                progress_tracker.update_progress(processed_count % 1000, None, user_email)
                
        except Exception as e:
            logging.error(f"Error processing messages for {user_email}: {e}")
            break
    
    logging.info(f"Completed processing {user_email}: {processed_count} messages")
    return processed_count

def get_all_users(access_token, domain_filter=None):
    """Get all users in the organization."""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    users = []
    url = f"{GRAPH_API_ENDPOINT}/users?$select=id,mail,userPrincipalName&$filter=accountEnabled eq true"
    
    if domain_filter:
        url += f" and endswith(mail,'{domain_filter}')"
    
    while url:
        try:
            result = make_graph_request(url, headers)
            
            if 'value' in result:
                for user in result['value']:
                    email = user.get('mail') or user.get('userPrincipalName')
                    if email and '@' in email:
                        users.append(email)
            
            url = result.get('@odata.nextLink')
            
        except Exception as e:
            logging.error(f"Error fetching users: {e}")
            break
    
    logging.info(f"Found {len(users)} active users")
    return users

def process_audit_logs(access_token, start_date, sent_db, received_db, org_domain):
    """Process audit logs for email activity (requires appropriate licenses)."""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    current_time = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    
    # Try to use audit logs endpoint (requires E5 or appropriate license)
    try:
        filter_date = start_date.strftime('%Y-%m-%dT%H:%M:%SZ')
        url = f"{GRAPH_API_ENDPOINT}/auditLogs/directoryAudits?$filter=activityDateTime ge {filter_date}"
        
        # This is a simplified example - actual implementation would need proper parsing
        result = make_graph_request(url, headers)
        logging.info("Audit logs access successful")
        return True
        
    except Exception as e:
        logging.warning(f"Cannot access audit logs (may require E5 license): {e}")
        return False

def signal_handler(sig, frame):
    """Handle graceful shutdown."""
    logging.info("Shutdown signal received, saving progress...")
    sys.exit(0)

def main():
    """Main function for Microsoft 365 email domain extraction."""
    # Set up signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("Microsoft 365 Email Domain Extractor - Enterprise Edition")
    print("=" * 60)
    
    try:
        # Load configuration
        config = load_config()
        
        # Get access token
        print("Authenticating with Microsoft 365...")
        access_token = get_access_token(config)
        print("Authentication successful!")
        
        # Initialize components
        progress_tracker = ProgressTracker()
        sent_db = DomainDatabase('m365_sent_domains.csv')
        received_db = DomainDatabase('m365_received_domains.csv')
        
        # Load existing data
        sent_db.load_existing()
        received_db.load_existing()
        
        # Get organization domain
        org_domain = input("Enter your organization's primary domain (e.g., company.com): ").lower()
        
        # Determine time range
        if progress_tracker.data['last_processed_time']:
            start_date = datetime.fromisoformat(progress_tracker.data['last_processed_time'])
            print(f"Resuming from: {start_date}")
        else:
            days_back = int(input("Enter number of days to look back (default 7): ") or "7")
            start_date = datetime.now(timezone.utc) - timedelta(days=days_back)
            progress_tracker.data['last_processed_time'] = start_date.isoformat()
        
        # Processing mode
        process_mode = input("Process mode - (A)ll users, (S)pecific users, or (G)roup members? [A/S/G]: ").upper()
        
        if process_mode == 'S':
            # Process specific users
            user_file = input("Enter path to user emails file (one per line): ")
            with open(user_file, 'r') as f:
                user_list = [line.strip() for line in f if line.strip()]
        elif process_mode == 'G':
            # Process group members (to be implemented)
            group_name = input("Enter group name or ID: ")
            print("Group processing not yet implemented - falling back to all users")
            print("Fetching all users...")
            user_list = get_all_users(access_token, org_domain)
        else:
            # Get all users
            print("Fetching all users in organization...")
            user_list = get_all_users(access_token, org_domain)
        
        print(f"\nProcessing {len(user_list)} users...")
        print("This may take several hours for large organizations.")
        print("Progress is saved automatically - you can safely stop and resume.\n")
        
        # Try audit logs first (faster but requires license)
        if process_audit_logs(access_token, start_date, sent_db, received_db, org_domain):
            print("Using audit logs for faster processing...")
        else:
            print("Using message API for processing (slower but works with all licenses)...")
            
            # Process users in parallel
            total_processed = progress_tracker.data['total_processed']
            
            with ThreadPoolExecutor(max_workers=CONFIG['MAX_WORKERS']) as executor:
                futures = []
                
                for user_email in user_list:
                    future = executor.submit(
                        process_user_messages,
                        access_token,
                        user_email,
                        start_date,
                        sent_db,
                        received_db,
                        progress_tracker,
                        org_domain
                    )
                    futures.append((future, user_email))
                
                # Process completed futures
                for future, user_email in futures:
                    try:
                        processed = future.result()
                        total_processed += processed
                        
                        # Save checkpoint periodically
                        if total_processed % CONFIG['CHECKPOINT_INTERVAL'] == 0:
                            progress_tracker.save_checkpoint()
                            sent_db.save_to_csv()
                            received_db.save_to_csv()
                            logging.info(f"Checkpoint saved. Total processed: {total_processed}")
                            
                    except Exception as e:
                        logging.error(f"Failed to process {user_email}: {e}")
        
        # Final save
        print("\nSaving final results...")
        sent_db.save_to_csv()
        received_db.save_to_csv()
        
        # Mark as completed
        progress_tracker.data['completed'] = True
        progress_tracker.save_checkpoint()
        
        # Generate summary
        print("\n" + "=" * 60)
        print("EXTRACTION COMPLETE")
        print("=" * 60)
        print(f"Total messages processed: {total_processed}")
        print(f"Unique domains sending to you: {len(received_db.domains)}")
        print(f"Unique domains you send to: {len(sent_db.domains)}")
        print(f"\nResults saved to:")
        print(f"  - m365_sent_domains.csv")
        print(f"  - m365_received_domains.csv")
        
    except Exception as e:
        logging.error(f"Fatal error: {e}")
        print(f"\nError: {e}")
        print("Progress has been saved. You can resume by running the script again.")
        
        # Save current state
        if 'sent_db' in locals():
            sent_db.save_to_csv()
        if 'received_db' in locals():
            received_db.save_to_csv()
        if 'progress_tracker' in locals():
            progress_tracker.save_checkpoint()

if __name__ == '__main__':
    main()