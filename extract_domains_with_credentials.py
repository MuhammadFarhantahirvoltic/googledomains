import os
import csv
import json
import time
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import msal
import requests
from getpass import getpass

# Microsoft Graph API endpoint
GRAPH_API_ENDPOINT = 'https://graph.microsoft.com/v1.0'

# Public client ID - Using Azure CLI app ID which has broader consent
CLIENT_ID = "04b07795-8ddb-461a-bbee-02f9e1bf7b46"  # Microsoft Azure CLI

# Scopes for delegated permissions
SCOPES = [
    'Mail.Read',
    'Mail.ReadBasic',
    'User.Read.All',
    'Mail.Read.Shared'
]

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('domain_extraction.log'),
        logging.StreamHandler()
    ]
)

class M365DomainExtractor:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.access_token = None
        self.org_domain = username.split('@')[1].lower()
        self.sent_domains = defaultdict(int)
        self.received_domains = defaultdict(int)
        
    def authenticate(self):
        """Authenticate using username and password."""
        try:
            # Extract tenant from email domain
            tenant = self.username.split('@')[1]
            authority = f"https://login.microsoftonline.com/{tenant}"
            
            # Create public client application
            app = msal.PublicClientApplication(
                CLIENT_ID,
                authority=authority
            )
            
            # Try to acquire token with username/password
            result = app.acquire_token_by_username_password(
                username=self.username,
                password=self.password,
                scopes=SCOPES
            )
            
            if "access_token" in result:
                self.access_token = result['access_token']
                logging.info(f"Successfully authenticated as {self.username}")
                return True
            else:
                error = result.get('error_description', result.get('error', 'Unknown error'))
                logging.error(f"Authentication failed: {error}")
                
                # If MFA is required, we'll need to handle it differently
                if 'AADSTS50076' in str(error) or 'AADSTS50079' in str(error):
                    logging.info("MFA is required. Attempting device flow authentication...")
                    return self.authenticate_device_flow(app)
                return False
                
        except Exception as e:
            logging.error(f"Authentication error: {e}")
            return False
    
    def authenticate_device_flow(self, app):
        """Fallback to device flow for MFA scenarios."""
        try:
            flow = app.initiate_device_flow(scopes=SCOPES)
            
            if "user_code" not in flow:
                raise ValueError("Failed to create device flow")
            
            print("\n" + "="*60)
            print("MFA AUTHENTICATION REQUIRED")
            print("="*60)
            print(flow['message'])
            print("="*60 + "\n")
            
            # Wait for user to complete authentication
            result = app.acquire_token_by_device_flow(flow)
            
            if "access_token" in result:
                self.access_token = result['access_token']
                logging.info("Successfully authenticated using device flow")
                return True
            else:
                logging.error(f"Device flow authentication failed: {result.get('error_description', 'Unknown error')}")
                return False
                
        except Exception as e:
            logging.error(f"Device flow error: {e}")
            return False
    
    def make_graph_request(self, url, params=None):
        """Make a request to Microsoft Graph API."""
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 401:
                logging.error("Token expired or invalid. Please re-authenticate.")
                return None
            elif response.status_code == 403:
                logging.error("Insufficient permissions. Admin rights required.")
                return None
            elif response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 5))
                logging.warning(f"Rate limited. Waiting {retry_after} seconds...")
                time.sleep(retry_after)
                return self.make_graph_request(url, params)
            else:
                logging.error(f"API request failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logging.error(f"Request error: {e}")
            return None
    
    def extract_domain(self, email):
        """Extract domain from email address."""
        if email and '@' in email:
            return email.split('@')[1].lower()
        return None
    
    def get_all_users(self):
        """Get all users in the organization."""
        users = []
        url = f"{GRAPH_API_ENDPOINT}/users"
        params = {
            '$select': 'id,mail,userPrincipalName',
            '$filter': 'accountEnabled eq true',
            '$top': 999
        }
        
        while url:
            result = self.make_graph_request(url, params if url == f"{GRAPH_API_ENDPOINT}/users" else None)
            
            if result and 'value' in result:
                for user in result['value']:
                    email = user.get('mail') or user.get('userPrincipalName')
                    if email and '@' in email:
                        users.append(email)
                
                # Get next page
                url = result.get('@odata.nextLink')
            else:
                break
        
        logging.info(f"Found {len(users)} active users")
        return users
    
    def process_user_messages(self, user_email, days_back=7):
        """Process messages for a specific user."""
        try:
            # Calculate date filter
            start_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime('%Y-%m-%dT%H:%M:%SZ')
            
            # Build URL for messages
            url = f"{GRAPH_API_ENDPOINT}/users/{user_email}/messages"
            params = {
                '$filter': f"receivedDateTime ge {start_date}",
                '$select': 'sender,from,toRecipients,ccRecipients,bccRecipients',
                '$top': 100
            }
            
            message_count = 0
            
            while url:
                result = self.make_graph_request(url, params if not '@odata.nextLink' in url else None)
                
                if result and 'value' in result:
                    for message in result['value']:
                        message_count += 1
                        
                        # Process sender (received emails)
                        sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                        sender_domain = self.extract_domain(sender)
                        if sender_domain and sender_domain != self.org_domain:
                            self.received_domains[sender_domain] += 1
                        
                        # Process recipients (sent emails)
                        recipients = []
                        recipients.extend(message.get('toRecipients', []))
                        recipients.extend(message.get('ccRecipients', []))
                        recipients.extend(message.get('bccRecipients', []))
                        
                        for recipient in recipients:
                            recipient_email = recipient.get('emailAddress', {}).get('address', '')
                            recipient_domain = self.extract_domain(recipient_email)
                            if recipient_domain and recipient_domain != self.org_domain:
                                self.sent_domains[recipient_domain] += 1
                    
                    # Get next page
                    url = result.get('@odata.nextLink')
                else:
                    break
            
            logging.info(f"Processed {message_count} messages for {user_email}")
            return message_count
            
        except Exception as e:
            logging.error(f"Error processing messages for {user_email}: {e}")
            return 0
    
    def process_my_messages(self, days_back=7):
        """Process messages for the authenticated user."""
        try:
            print(f"\nProcessing emails for {self.username}...")
            
            # Calculate date filter
            start_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime('%Y-%m-%dT%H:%M:%SZ')
            
            # Build URL for messages
            url = f"{GRAPH_API_ENDPOINT}/me/messages"
            params = {
                '$filter': f"receivedDateTime ge {start_date}",
                '$select': 'sender,from,toRecipients,ccRecipients,bccRecipients,receivedDateTime',
                '$top': 100,
                '$orderby': 'receivedDateTime desc'
            }
            
            message_count = 0
            
            while url:
                result = self.make_graph_request(url, params if not '@odata.nextLink' in url else None)
                
                if result and 'value' in result:
                    for message in result['value']:
                        message_count += 1
                        
                        # Process sender (received emails)
                        sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                        sender_domain = self.extract_domain(sender)
                        if sender_domain and sender_domain != self.org_domain:
                            self.received_domains[sender_domain] += 1
                        
                        # Process recipients (sent emails)
                        recipients = []
                        recipients.extend(message.get('toRecipients', []))
                        recipients.extend(message.get('ccRecipients', []))
                        recipients.extend(message.get('bccRecipients', []))
                        
                        for recipient in recipients:
                            recipient_email = recipient.get('emailAddress', {}).get('address', '')
                            recipient_domain = self.extract_domain(recipient_email)
                            if recipient_domain and recipient_domain != self.org_domain:
                                self.sent_domains[recipient_domain] += 1
                        
                        # Show progress
                        if message_count % 100 == 0:
                            print(f"  Processed {message_count} messages...")
                    
                    # Get next page
                    url = result.get('@odata.nextLink')
                else:
                    break
            
            print(f"  Total messages processed: {message_count}")
            return message_count
            
        except Exception as e:
            logging.error(f"Error processing messages: {e}")
            return 0
    
    def save_results(self):
        """Save domain results to CSV files."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save sent domains
        sent_file = f'sent_domains_{timestamp}.csv'
        with open(sent_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['domain', 'email_count'])
            for domain, count in sorted(self.sent_domains.items(), key=lambda x: x[1], reverse=True):
                writer.writerow([domain, count])
        
        # Save received domains
        received_file = f'received_domains_{timestamp}.csv'
        with open(received_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['domain', 'email_count'])
            for domain, count in sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True):
                writer.writerow([domain, count])
        
        return sent_file, received_file
    
    def display_summary(self):
        """Display summary of results."""
        print("\n" + "="*60)
        print("EXTRACTION SUMMARY")
        print("="*60)
        
        print(f"\nDomains you send emails to (Top 20):")
        print("-" * 40)
        for domain, count in sorted(self.sent_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain}: {count} emails")
        
        print(f"\nDomains sending emails to you (Top 20):")
        print("-" * 40)
        for domain, count in sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain}: {count} emails")
        
        print("\n" + "="*60)
        print(f"Total unique domains you send to: {len(self.sent_domains)}")
        print(f"Total unique domains sending to you: {len(self.received_domains)}")
        print("="*60)

def main():
    print("\n" + "="*60)
    print("Microsoft 365 Email Domain Extractor")
    print("Using Admin Credentials")
    print("="*60)
    
    # Credentials
    username = "awais@wowoutreachbloom.com"
    password = "70izJm7-zLWD"
    
    # Create extractor
    extractor = M365DomainExtractor(username, password)
    
    # Authenticate
    print("\nAuthenticating with Microsoft 365...")
    if not extractor.authenticate():
        print("Authentication failed. Please check your credentials.")
        return
    
    print("Authentication successful!")
    
    # Get extraction parameters
    try:
        days_back = int(input("\nHow many days back to analyze? (default: 7): ") or "7")
    except:
        days_back = 7
    
    print("\nExtraction Options:")
    print("1. Process only my mailbox (faster)")
    print("2. Process all accessible mailboxes (requires admin permissions)")
    
    choice = input("\nSelect option (1 or 2, default: 1): ") or "1"
    
    if choice == "2":
        # Try to get all users
        print("\nAttempting to fetch all users...")
        users = extractor.get_all_users()
        
        if users:
            print(f"Found {len(users)} users. Processing...")
            
            # Limit to first 10 users for testing
            max_users = input(f"Process how many users? (max: {len(users)}, default: 10): ") or "10"
            try:
                max_users = min(int(max_users), len(users))
            except:
                max_users = 10
            
            for i, user_email in enumerate(users[:max_users], 1):
                print(f"\nProcessing user {i}/{max_users}: {user_email}")
                extractor.process_user_messages(user_email, days_back)
                time.sleep(1)  # Rate limiting
        else:
            print("Could not fetch users. Processing only your mailbox...")
            extractor.process_my_messages(days_back)
    else:
        # Process only authenticated user's messages
        extractor.process_my_messages(days_back)
    
    # Display and save results
    extractor.display_summary()
    
    # Save to CSV
    print("\nSaving results to CSV files...")
    sent_file, received_file = extractor.save_results()
    print(f"Results saved to:")
    print(f"  - {sent_file}")
    print(f"  - {received_file}")
    
    print("\nExtraction complete!")

if __name__ == '__main__':
    main()