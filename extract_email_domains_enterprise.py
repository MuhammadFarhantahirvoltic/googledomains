import os
import csv
import pickle
import json
import time
import logging
from collections import defaultdict
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import threading
from queue import Queue
import signal
import sys

# Define the SCOPES
SCOPES = ['https://www.googleapis.com/auth/admin.reports.audit.readonly']

# Configuration for large-scale operations
CONFIG = {
    'MAX_WORKERS': 10,  # Number of parallel threads
    'BATCH_SIZE': 1000,  # Max results per API call
    'RETRY_ATTEMPTS': 5,  # Number of retries for failed requests
    'RETRY_DELAY': 2,  # Initial delay between retries (exponential backoff)
    'API_QUOTA_DELAY': 0.1,  # Delay between API calls to respect quota
    'CHECKPOINT_INTERVAL': 10000,  # Save progress every N records
    'MAX_DOMAINS_IN_MEMORY': 100000,  # Max domains to keep in memory before flushing
}

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(threadName)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('enterprise_extraction.log'),
        logging.StreamHandler()
    ]
)

class ProgressTracker:
    """Track and save progress for resume capability."""
    
    def __init__(self, checkpoint_file='checkpoint.json'):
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
            'page_tokens': {},
            'completed': False
        }
    
    def save_checkpoint(self):
        """Save checkpoint to file."""
        with self.lock:
            with open(self.checkpoint_file, 'w') as f:
                json.dump(self.data, f, indent=2)
    
    def update_progress(self, processed_count, page_token=None, user_key=None):
        """Update progress information."""
        with self.lock:
            self.data['total_processed'] += processed_count
            if page_token and user_key:
                self.data['page_tokens'][user_key] = page_token
            elif user_key and user_key in self.data['page_tokens']:
                del self.data['page_tokens'][user_key]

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

def authenticate_google_account():
    """Authenticate and return Google credentials."""
    creds = None
    
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    
    return creds

def extract_domain(email):
    """Extract domain from email address."""
    if '@' in email:
        return email.split('@')[1].lower()
    return None

def process_user_batch(service, user_keys, start_time, sent_db, received_db, progress_tracker):
    """Process a batch of users in parallel."""
    current_time = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    
    def process_single_user(user_key):
        """Process emails for a single user."""
        page_token = progress_tracker.data['page_tokens'].get(user_key)
        user_processed = 0
        retry_count = 0
        
        while True:
            try:
                # Add delay to respect API quotas
                time.sleep(CONFIG['API_QUOTA_DELAY'])
                
                # Make API request
                results = service.activities().list(
                    userKey=user_key,
                    applicationName='gmail',
                    startTime=start_time,
                    maxResults=CONFIG['BATCH_SIZE'],
                    pageToken=page_token
                ).execute()
                
                if 'items' in results:
                    for activity in results['items']:
                        user_processed += 1
                        
                        # Get actor email
                        actor_email = activity.get('actor', {}).get('email', '')
                        actor_domain = extract_domain(actor_email)
                        
                        # Process events
                        for event in activity.get('events', []):
                            event_name = event.get('name', '')
                            
                            if event_name in ['email_sent', 'email_received', 'message_sent', 'message_received']:
                                for param in event.get('parameters', []):
                                    param_name = param.get('name', '')
                                    param_value = param.get('value', '')
                                    
                                    # Extract recipient domains
                                    if param_name in ['destination_address', 'to', 'recipient']:
                                        domain = extract_domain(param_value)
                                        if domain and domain != actor_domain:
                                            sent_db.update_domain(domain, 1, current_time)
                                    
                                    # Extract sender domains
                                    elif param_name in ['source_address', 'from', 'sender']:
                                        domain = extract_domain(param_value)
                                        if domain and domain != actor_domain:
                                            received_db.update_domain(domain, 1, current_time)
                        
                        # Update progress periodically
                        if user_processed % 1000 == 0:
                            progress_tracker.update_progress(1000)
                            logging.info(f"User {user_key}: Processed {user_processed} activities")
                
                # Check for next page
                page_token = results.get('nextPageToken')
                if not page_token:
                    break
                    
                # Reset retry count on success
                retry_count = 0
                
            except HttpError as error:
                if error.resp.status == 403 and retry_count < CONFIG['RETRY_ATTEMPTS']:
                    # Rate limit hit, exponential backoff
                    retry_count += 1
                    delay = CONFIG['RETRY_DELAY'] * (2 ** retry_count)
                    logging.warning(f"Rate limit hit for user {user_key}, retrying in {delay}s")
                    time.sleep(delay)
                    continue
                else:
                    logging.error(f"Error processing user {user_key}: {error}")
                    break
            except Exception as e:
                logging.error(f"Unexpected error for user {user_key}: {e}")
                break
        
        # Update final progress
        if user_processed > 0:
            progress_tracker.update_progress(user_processed % 1000, None, user_key)
        
        return user_processed
    
    # Process users in parallel
    total_processed = 0
    with ThreadPoolExecutor(max_workers=CONFIG['MAX_WORKERS']) as executor:
        future_to_user = {executor.submit(process_single_user, user): user for user in user_keys}
        
        for future in as_completed(future_to_user):
            user = future_to_user[future]
            try:
                processed = future.result()
                total_processed += processed
                logging.info(f"Completed processing user {user}: {processed} activities")
            except Exception as e:
                logging.error(f"Failed to process user {user}: {e}")
    
    return total_processed

def get_all_users(service, domain):
    """Get all users in the domain."""
    users = []
    page_token = None
    
    directory_service = build('admin', 'directory_v1', credentials=service._http.credentials)
    
    while True:
        try:
            results = directory_service.users().list(
                domain=domain,
                maxResults=500,
                pageToken=page_token
            ).execute()
            
            users.extend([user['primaryEmail'] for user in results.get('users', [])])
            
            page_token = results.get('nextPageToken')
            if not page_token:
                break
                
        except HttpError as error:
            logging.error(f"Error fetching users: {error}")
            break
    
    logging.info(f"Found {len(users)} users in domain")
    return users

def signal_handler(sig, frame):
    """Handle graceful shutdown."""
    logging.info("Shutdown signal received, saving progress...")
    sys.exit(0)

def main():
    """Main function for enterprise-scale domain extraction."""
    # Set up signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("Google Workspace Email Domain Extractor - Enterprise Edition")
    print("=" * 60)
    
    try:
        # Authenticate
        creds = authenticate_google_account()
        service = build('admin', 'reports_v1', credentials=creds)
        
        # Initialize components
        progress_tracker = ProgressTracker()
        sent_db = DomainDatabase('all_sent_domains.csv')
        received_db = DomainDatabase('all_received_domains.csv')
        
        # Load existing data
        sent_db.load_existing()
        received_db.load_existing()
        
        # Determine time range
        if progress_tracker.data['last_processed_time']:
            start_time = progress_tracker.data['last_processed_time']
            print(f"Resuming from: {start_time}")
        else:
            days_back = int(input("Enter number of days to look back (default 7): ") or "7")
            start_time = (datetime.utcnow() - timedelta(days=days_back)).isoformat() + 'Z'
            progress_tracker.data['last_processed_time'] = start_time
        
        # Get domain
        domain = input("Enter your Google Workspace domain (e.g., company.com): ")
        
        # Option to process all users or specific admins
        process_mode = input("Process mode - (A)ll users or (S)pecific admins? [A/S]: ").upper()
        
        if process_mode == 'S':
            # Process specific admin accounts
            admin_file = input("Enter path to admin emails file (one per line): ")
            with open(admin_file, 'r') as f:
                user_list = [line.strip() for line in f if line.strip()]
        else:
            # Get all users
            print("Fetching all users in domain...")
            user_list = get_all_users(service, domain)
        
        print(f"\nProcessing {len(user_list)} users...")
        print("This may take several hours for large organizations.")
        print("Progress is saved automatically - you can safely stop and resume.\n")
        
        # Process users in batches
        batch_size = 50  # Process 50 users at a time
        total_processed = progress_tracker.data['total_processed']
        
        for i in range(0, len(user_list), batch_size):
            batch = user_list[i:i + batch_size]
            logging.info(f"Processing batch {i//batch_size + 1} of {len(user_list)//batch_size + 1}")
            
            batch_processed = process_user_batch(
                service, batch, start_time, sent_db, received_db, progress_tracker
            )
            
            total_processed += batch_processed
            
            # Save checkpoint
            if total_processed % CONFIG['CHECKPOINT_INTERVAL'] == 0:
                progress_tracker.save_checkpoint()
                sent_db.save_to_csv()
                received_db.save_to_csv()
                logging.info(f"Checkpoint saved. Total processed: {total_processed}")
        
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
        print(f"Total activities processed: {total_processed}")
        print(f"Unique domains sending to you: {len(received_db.domains)}")
        print(f"Unique domains you send to: {len(sent_db.domains)}")
        print(f"\nResults saved to:")
        print(f"  - all_sent_domains.csv")
        print(f"  - all_received_domains.csv")
        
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