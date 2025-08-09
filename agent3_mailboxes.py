#!/usr/bin/env python3
"""
Complete mailbox extraction script that:
1. Processes users from users_database.json or fetches from Graph API
2. Extracts messages from each user's mailbox
3. Gets sender and recipient domains
4. Handles rate limiting and throttling
5. Implements parallel processing with 20 workers
6. Saves raw data to mailbox_data.json
7. Includes retry logic for failed requests
"""

import json
import requests
import time
import csv
from datetime import datetime, timedelta
from collections import defaultdict
import concurrent.futures
import threading
import random
import os
import logging
from typing import Dict, List, Any, Optional, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mailbox_extraction.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RateLimiter:
    """Handle rate limiting for API calls"""
    
    def __init__(self, max_requests_per_minute: int = 600):
        self.max_requests = max_requests_per_minute
        self.requests = []
        self.lock = threading.Lock()
    
    def wait_if_needed(self):
        """Wait if rate limit would be exceeded"""
        with self.lock:
            now = time.time()
            # Remove requests older than 1 minute
            self.requests = [req_time for req_time in self.requests if now - req_time < 60]
            
            if len(self.requests) >= self.max_requests:
                # Calculate wait time
                oldest_request = min(self.requests)
                wait_time = 60 - (now - oldest_request) + 1
                if wait_time > 0:
                    logger.info(f"Rate limit reached. Waiting {wait_time:.1f} seconds...")
                    time.sleep(wait_time)
            
            self.requests.append(now)

class MailboxExtractor:
    """Main class for mailbox extraction"""
    
    def __init__(self):
        self.load_config()
        self.rate_limiter = RateLimiter(max_requests_per_minute=500)
        self.org_domains = {'wowoutreachbloom.com', 'onmicrosoft.com'}
        
        # Global stats tracking
        self.stats = {
            'total_users': 0,
            'processed_users': 0,
            'failed_users': 0,
            'users_with_messages': 0,
            'total_messages': 0,
            'total_api_calls': 0,
            'retry_attempts': 0,
            'rate_limit_hits': 0,
            'start_time': time.time(),
            'extraction_errors': []
        }
        
        # Thread-safe collections
        self.all_mailbox_data = []
        self.all_sent_domains = defaultdict(int)
        self.all_received_domains = defaultdict(int)
        self.data_lock = threading.Lock()
    
    def load_config(self):
        """Load Azure app configuration"""
        try:
            with open('azure_app_config.json', 'r') as f:
                config = json.load(f)
            
            self.tenant_id = config['tenant_id']
            self.client_id = config['client_id']
            self.client_secret = config['client_secret']
            
            logger.info("✓ Azure configuration loaded successfully")
            
        except FileNotFoundError:
            logger.error("❌ azure_app_config.json not found")
            raise
        except json.JSONDecodeError:
            logger.error("❌ Invalid JSON in azure_app_config.json")
            raise
        except KeyError as e:
            logger.error(f"❌ Missing key in config: {e}")
            raise
    
    def get_access_token(self, max_retries: int = 3) -> Optional[str]:
        """Get access token with retry logic"""
        for attempt in range(max_retries):
            try:
                self.rate_limiter.wait_if_needed()
                
                response = requests.post(
                    f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token",
                    data={
                        'grant_type': 'client_credentials',
                        'client_id': self.client_id,
                        'client_secret': self.client_secret,
                        'scope': 'https://graph.microsoft.com/.default'
                    },
                    timeout=30
                )
                
                self.stats['total_api_calls'] += 1
                
                if response.status_code == 200:
                    token = response.json().get('access_token')
                    logger.info("✓ Access token obtained successfully")
                    return token
                else:
                    logger.warning(f"Token request failed: {response.status_code} - {response.text}")
                    
            except Exception as e:
                logger.warning(f"Token request attempt {attempt + 1} failed: {str(e)}")
                self.stats['retry_attempts'] += 1
                
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                    time.sleep(wait_time)
        
        logger.error("❌ Failed to obtain access token after all retries")
        return None
    
    def load_or_fetch_users(self, token: str) -> List[Dict[str, Any]]:
        """Load users from database or fetch from Graph API"""
        
        # Try to load from users_database.json first
        if os.path.exists('users_database.json'):
            try:
                with open('users_database.json', 'r') as f:
                    users_data = json.load(f)
                
                if isinstance(users_data, list):
                    users = users_data
                elif isinstance(users_data, dict) and 'users' in users_data:
                    users = users_data['users']
                else:
                    logger.warning("Unexpected users_database.json format, fetching from API instead")
                    users = self.fetch_users_from_api(token)
                
                logger.info(f"✓ Loaded {len(users)} users from users_database.json")
                return users
                
            except (json.JSONDecodeError, KeyError) as e:
                logger.warning(f"Error reading users_database.json: {e}. Fetching from API instead")
        
        # Fetch from Graph API if no local database
        logger.info("Fetching users from Microsoft Graph API...")
        return self.fetch_users_from_api(token)
    
    def fetch_users_from_api(self, token: str) -> List[Dict[str, Any]]:
        """Fetch all users from Microsoft Graph API"""
        headers = {'Authorization': f'Bearer {token}'}
        all_users = []
        
        url = "https://graph.microsoft.com/v1.0/users"
        params = {
            '$select': 'id,mail,userPrincipalName,displayName,accountEnabled,jobTitle,department',
            '$filter': 'accountEnabled eq true',
            '$top': 999
        }
        
        page_count = 0
        max_pages = 10  # Limit to prevent infinite loops
        
        while url and page_count < max_pages:
            try:
                self.rate_limiter.wait_if_needed()
                
                if page_count == 0:
                    response = requests.get(url, headers=headers, params=params, timeout=30)
                else:
                    response = requests.get(url, headers=headers, timeout=30)
                
                self.stats['total_api_calls'] += 1
                
                if response.status_code == 200:
                    data = response.json()
                    batch_users = data.get('value', [])
                    all_users.extend(batch_users)
                    
                    page_count += 1
                    logger.info(f"  Fetched page {page_count}: {len(batch_users)} users (total: {len(all_users)})")
                    
                    # Check for next page
                    url = data.get('@odata.nextLink')
                    
                elif response.status_code == 429:
                    # Rate limited
                    self.stats['rate_limit_hits'] += 1
                    retry_after = int(response.headers.get('Retry-After', 60))
                    logger.warning(f"Rate limited. Waiting {retry_after} seconds...")
                    time.sleep(retry_after + 5)
                    
                else:
                    logger.error(f"Failed to fetch users: {response.status_code} - {response.text}")
                    break
                    
            except Exception as e:
                logger.error(f"Error fetching users: {str(e)}")
                break
        
        logger.info(f"✓ Fetched {len(all_users)} users from Microsoft Graph API")
        
        # Save users to local database for future use
        try:
            users_db = {
                'timestamp': datetime.now().isoformat(),
                'total_users': len(all_users),
                'users': all_users
            }
            
            with open('users_database.json', 'w') as f:
                json.dump(users_db, f, indent=2)
            
            logger.info("✓ Users saved to users_database.json for future use")
            
        except Exception as e:
            logger.warning(f"Could not save users database: {e}")
        
        return all_users
    
    def extract_user_messages(self, token: str, user: Dict[str, Any], max_messages: int = 100) -> Dict[str, Any]:
        """Extract messages from a single user's mailbox with retry logic"""
        user_id = user.get('id', '')
        user_email = user.get('mail') or user.get('userPrincipalName', '')
        user_name = user.get('displayName', user_email)
        
        user_data = {
            'user_id': user_id,
            'user_email': user_email,
            'user_name': user_name,
            'department': user.get('department', ''),
            'job_title': user.get('jobTitle', ''),
            'messages': [],
            'message_count': 0,
            'sent_domains': defaultdict(int),
            'received_domains': defaultdict(int),
            'extraction_timestamp': datetime.now().isoformat(),
            'success': False,
            'error': None
        }
        
        if not user_id:
            user_data['error'] = 'Missing user ID'
            return user_data
        
        headers = {'Authorization': f'Bearer {token}'}
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                self.rate_limiter.wait_if_needed()
                
                # Get user's messages with detailed information
                url = f"https://graph.microsoft.com/v1.0/users/{user_id}/messages"
                params = {
                    '$select': 'id,subject,sender,toRecipients,ccRecipients,receivedDateTime,createdDateTime,hasAttachments,importance',
                    '$top': max_messages,
                    '$orderby': 'receivedDateTime desc',
                    '$filter': 'receivedDateTime ge ' + (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
                }
                
                response = requests.get(url, headers=headers, params=params, timeout=30)
                self.stats['total_api_calls'] += 1
                
                if response.status_code == 200:
                    data = response.json()
                    messages = data.get('value', [])
                    
                    user_data['message_count'] = len(messages)
                    
                    for message in messages:
                        message_data = {
                            'id': message.get('id', ''),
                            'subject': message.get('subject', ''),
                            'received_date': message.get('receivedDateTime', ''),
                            'created_date': message.get('createdDateTime', ''),
                            'has_attachments': message.get('hasAttachments', False),
                            'importance': message.get('importance', 'normal'),
                            'sender': {},
                            'recipients': []
                        }
                        
                        # Process sender
                        sender_info = message.get('sender', {}).get('emailAddress', {})
                        sender_email = sender_info.get('address', '').lower()
                        sender_name = sender_info.get('name', '')
                        
                        if sender_email:
                            message_data['sender'] = {
                                'email': sender_email,
                                'name': sender_name
                            }
                            
                            if '@' in sender_email:
                                domain = sender_email.split('@')[1].lower()
                                if domain not in self.org_domains:
                                    user_data['received_domains'][domain] += 1
                        
                        # Process recipients (TO and CC)
                        all_recipients = message.get('toRecipients', []) + message.get('ccRecipients', [])
                        for recipient in all_recipients:
                            recip_info = recipient.get('emailAddress', {})
                            recip_email = recip_info.get('address', '').lower()
                            recip_name = recip_info.get('name', '')
                            
                            if recip_email:
                                message_data['recipients'].append({
                                    'email': recip_email,
                                    'name': recip_name
                                })
                                
                                if '@' in recip_email:
                                    domain = recip_email.split('@')[1].lower()
                                    if domain not in self.org_domains:
                                        user_data['sent_domains'][domain] += 1
                        
                        user_data['messages'].append(message_data)
                    
                    user_data['success'] = True
                    
                    if len(messages) > 0:
                        logger.debug(f"✓ {user_name}: {len(messages)} messages extracted")
                    
                    return user_data
                
                elif response.status_code == 429:
                    # Rate limited
                    self.stats['rate_limit_hits'] += 1
                    retry_after = int(response.headers.get('Retry-After', 30))
                    logger.warning(f"Rate limited for user {user_name}. Waiting {retry_after}s...")
                    time.sleep(retry_after + random.uniform(1, 5))
                    continue
                
                elif response.status_code == 404:
                    # User not found or no mailbox
                    user_data['error'] = 'User not found or no mailbox'
                    logger.debug(f"User {user_name} has no mailbox or not found")
                    return user_data
                
                elif response.status_code == 403:
                    # Access denied
                    user_data['error'] = 'Access denied'
                    logger.debug(f"Access denied for user {user_name}")
                    return user_data
                
                else:
                    logger.warning(f"API error for user {user_name}: {response.status_code}")
                    user_data['error'] = f'HTTP {response.status_code}'
                    
                    if attempt < max_retries - 1:
                        wait_time = (2 ** attempt) + random.uniform(0, 2)
                        time.sleep(wait_time)
                        continue
            
            except Exception as e:
                logger.warning(f"Error processing user {user_name}, attempt {attempt + 1}: {str(e)}")
                user_data['error'] = str(e)
                self.stats['retry_attempts'] += 1
                
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) + random.uniform(0, 2)
                    time.sleep(wait_time)
        
        return user_data
    
    def process_user_batch(self, token: str, users_batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process a batch of users"""
        batch_results = []
        
        for user in users_batch:
            try:
                user_data = self.extract_user_messages(token, user)
                batch_results.append(user_data)
                
                # Update global stats and collections
                with self.data_lock:
                    self.all_mailbox_data.append(user_data)
                    
                    if user_data['success']:
                        self.stats['processed_users'] += 1
                        
                        if user_data['message_count'] > 0:
                            self.stats['users_with_messages'] += 1
                            self.stats['total_messages'] += user_data['message_count']
                        
                        # Aggregate domain counts
                        for domain, count in user_data['sent_domains'].items():
                            self.all_sent_domains[domain] += count
                        for domain, count in user_data['received_domains'].items():
                            self.all_received_domains[domain] += count
                    else:
                        self.stats['failed_users'] += 1
                        if user_data['error']:
                            self.stats['extraction_errors'].append({
                                'user': user_data['user_email'],
                                'error': user_data['error']
                            })
                
            except Exception as e:
                logger.error(f"Unexpected error processing user {user.get('displayName', 'unknown')}: {str(e)}")
                with self.data_lock:
                    self.stats['failed_users'] += 1
        
        return batch_results
    
    def save_mailbox_data(self):
        """Save all mailbox data to JSON file"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Prepare final data structure
        final_data = {
            'extraction_metadata': {
                'timestamp': datetime.now().isoformat(),
                'total_runtime_seconds': time.time() - self.stats['start_time'],
                'tenant_id': self.tenant_id,
                'extraction_stats': dict(self.stats)
            },
            'domain_summary': {
                'sent_domains': dict(self.all_sent_domains),
                'received_domains': dict(self.all_received_domains),
                'total_unique_sent_domains': len(self.all_sent_domains),
                'total_unique_received_domains': len(self.all_received_domains)
            },
            'user_mailbox_data': self.all_mailbox_data
        }
        
        # Save main data file
        mailbox_file = f'mailbox_data.json'
        try:
            with open(mailbox_file, 'w') as f:
                json.dump(final_data, f, indent=2, default=str)
            
            logger.info(f"✓ Mailbox data saved: {mailbox_file}")
            
            # Also save timestamped backup
            backup_file = f'mailbox_data_backup_{timestamp}.json'
            with open(backup_file, 'w') as f:
                json.dump(final_data, f, indent=2, default=str)
            
            logger.info(f"✓ Backup saved: {backup_file}")
            
        except Exception as e:
            logger.error(f"Error saving mailbox data: {str(e)}")
    
    def save_domain_reports(self):
        """Save domain analysis reports"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save sent domains CSV
        if self.all_sent_domains:
            sent_file = f'extracted_sent_domains_{timestamp}.csv'
            with open(sent_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['rank', 'domain', 'email_count', 'percentage'])
                
                total_sent = sum(self.all_sent_domains.values())
                for rank, (domain, count) in enumerate(
                    sorted(self.all_sent_domains.items(), key=lambda x: x[1], reverse=True), 1
                ):
                    percentage = (count / total_sent) * 100 if total_sent > 0 else 0
                    writer.writerow([rank, domain, count, f"{percentage:.2f}%"])
            
            logger.info(f"✓ Sent domains report: {sent_file}")
        
        # Save received domains CSV
        if self.all_received_domains:
            received_file = f'extracted_received_domains_{timestamp}.csv'
            with open(received_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['rank', 'domain', 'email_count', 'percentage'])
                
                total_received = sum(self.all_received_domains.values())
                for rank, (domain, count) in enumerate(
                    sorted(self.all_received_domains.items(), key=lambda x: x[1], reverse=True), 1
                ):
                    percentage = (count / total_received) * 100 if total_received > 0 else 0
                    writer.writerow([rank, domain, count, f"{percentage:.2f}%"])
            
            logger.info(f"✓ Received domains report: {received_file}")
    
    def print_summary(self):
        """Print extraction summary"""
        runtime = time.time() - self.stats['start_time']
        
        print("\n" + "="*80)
        print("MAILBOX EXTRACTION COMPLETE")
        print("="*80)
        
        print(f"\n📊 EXTRACTION STATISTICS:")
        print(f"  • Total users found: {self.stats['total_users']:,}")
        print(f"  • Successfully processed: {self.stats['processed_users']:,}")
        print(f"  • Failed to process: {self.stats['failed_users']:,}")
        print(f"  • Users with messages: {self.stats['users_with_messages']:,}")
        print(f"  • Total messages extracted: {self.stats['total_messages']:,}")
        print(f"  • Total API calls made: {self.stats['total_api_calls']:,}")
        print(f"  • Rate limit hits: {self.stats['rate_limit_hits']:,}")
        print(f"  • Retry attempts: {self.stats['retry_attempts']:,}")
        print(f"  • Total runtime: {runtime:.1f} seconds")
        
        print(f"\n📈 DOMAIN ANALYSIS:")
        print(f"  • Unique domains sent to: {len(self.all_sent_domains):,}")
        print(f"  • Unique domains received from: {len(self.all_received_domains):,}")
        
        if self.all_sent_domains:
            print(f"\n📤 TOP 10 DOMAINS SENT TO:")
            for i, (domain, count) in enumerate(
                sorted(self.all_sent_domains.items(), key=lambda x: x[1], reverse=True)[:10], 1
            ):
                print(f"  {i:2}. {domain:40} {count:5,} emails")
        
        if self.all_received_domains:
            print(f"\n📥 TOP 10 DOMAINS RECEIVED FROM:")
            for i, (domain, count) in enumerate(
                sorted(self.all_received_domains.items(), key=lambda x: x[1], reverse=True)[:10], 1
            ):
                print(f"  {i:2}. {domain:40} {count:5,} emails")
        
        if self.stats['extraction_errors']:
            print(f"\n⚠️  EXTRACTION ERRORS ({len(self.stats['extraction_errors'])}):")
            error_summary = defaultdict(int)
            for error in self.stats['extraction_errors'][:20]:  # Show first 20 errors
                error_summary[error['error']] += 1
            
            for error_type, count in sorted(error_summary.items(), key=lambda x: x[1], reverse=True):
                print(f"  • {error_type}: {count} users")
        
        print(f"\n📁 FILES CREATED:")
        print(f"  • mailbox_data.json - Complete mailbox data")
        print(f"  • mailbox_extraction.log - Detailed log file")
        if self.all_sent_domains:
            print(f"  • extracted_sent_domains_[timestamp].csv")
        if self.all_received_domains:
            print(f"  • extracted_received_domains_[timestamp].csv")
        
        print("\n" + "="*80)
        print("✅ EXTRACTION SUCCESSFUL!")
        print("="*80)
    
    def run_extraction(self):
        """Run the complete mailbox extraction"""
        logger.info("="*80)
        logger.info("STARTING COMPREHENSIVE MAILBOX EXTRACTION")
        logger.info("="*80)
        
        # Get access token
        logger.info("🔐 Obtaining access token...")
        token = self.get_access_token()
        if not token:
            logger.error("❌ Failed to obtain access token. Extraction aborted.")
            return
        
        # Load or fetch users
        logger.info("👥 Loading user data...")
        users = self.load_or_fetch_users(token)
        self.stats['total_users'] = len(users)
        
        if not users:
            logger.error("❌ No users found. Extraction aborted.")
            return
        
        logger.info(f"✓ Found {len(users)} users to process")
        
        # Process users in parallel batches
        logger.info(f"🚀 Starting parallel processing with 20 workers...")
        logger.info("This may take several minutes depending on the number of users and messages...")
        
        # Split users into batches for parallel processing
        batch_size = max(1, len(users) // 40)  # Create ~40 batches for 20 workers
        user_batches = [users[i:i + batch_size] for i in range(0, len(users), batch_size)]
        
        logger.info(f"Processing {len(user_batches)} batches with {batch_size} users each")
        
        # Process batches in parallel
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
            futures = [
                executor.submit(self.process_user_batch, token, batch) 
                for batch in user_batches
            ]
            
            completed_batches = 0
            for future in concurrent.futures.as_completed(futures):
                try:
                    batch_results = future.result()
                    completed_batches += 1
                    
                    # Log progress every 5 batches
                    if completed_batches % 5 == 0:
                        progress = (completed_batches / len(user_batches)) * 100
                        logger.info(f"Progress: {completed_batches}/{len(user_batches)} batches ({progress:.1f}%)")
                
                except Exception as e:
                    logger.error(f"Batch processing error: {str(e)}")
                    completed_batches += 1
        
        # Save results
        logger.info("💾 Saving extraction results...")
        self.save_mailbox_data()
        self.save_domain_reports()
        
        # Print summary
        self.print_summary()


def main():
    """Main execution function"""
    try:
        extractor = MailboxExtractor()
        extractor.run_extraction()
        
    except KeyboardInterrupt:
        logger.info("\n⏹️  Extraction interrupted by user")
        
    except Exception as e:
        logger.error(f"❌ Critical error during extraction: {str(e)}")
        raise


if __name__ == '__main__':
    main()