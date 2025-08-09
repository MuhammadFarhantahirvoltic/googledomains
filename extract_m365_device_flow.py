#!/usr/bin/env python3
import os
import csv
import time
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import msal
import requests

# Microsoft Graph API endpoint
GRAPH_API_ENDPOINT = 'https://graph.microsoft.com/v1.0'

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class M365DomainExtractor:
    def __init__(self):
        self.access_token = None
        self.username = None
        self.org_domain = None
        self.sent_domains = defaultdict(int)
        self.received_domains = defaultdict(int)
        
    def authenticate_device_flow(self):
        """Authenticate using device code flow."""
        try:
            # Get tenant from user
            tenant = "wowoutreachbloom.com"  # Using your domain
            
            # Using Microsoft Graph Explorer client ID (publicly available)
            client_id = "de8bc8b5-d9f9-48b1-a8ad-b748da725064"
            
            authority = f"https://login.microsoftonline.com/{tenant}"
            
            # Create public client
            app = msal.PublicClientApplication(
                client_id,
                authority=authority
            )
            
            # Request device code
            flow = app.initiate_device_flow(
                scopes=['Mail.Read', 'User.Read']
            )
            
            if "user_code" not in flow:
                raise ValueError("Failed to create device flow")
            
            print("\n" + "="*60)
            print("AUTHENTICATION REQUIRED")
            print("="*60)
            print("\nTo authenticate, please:")
            print(f"1. Visit: {flow['verification_uri']}")
            print(f"2. Enter code: {flow['user_code']}")
            print(f"3. Sign in with: awais@wowoutreachbloom.com")
            print("\nWaiting for authentication...")
            print("="*60 + "\n")
            
            # Wait for user to complete authentication
            result = app.acquire_token_by_device_flow(flow)
            
            if "access_token" in result:
                self.access_token = result['access_token']
                
                # Get user info
                user_info = self.get_user_info()
                if user_info:
                    self.username = user_info.get('mail') or user_info.get('userPrincipalName')
                    self.org_domain = self.username.split('@')[1].lower() if self.username else tenant
                
                logging.info(f"Successfully authenticated as {self.username}")
                return True
            else:
                error = result.get('error_description', result.get('error', 'Unknown error'))
                logging.error(f"Authentication failed: {error}")
                return False
                
        except Exception as e:
            logging.error(f"Authentication error: {e}")
            return False
    
    def get_user_info(self):
        """Get current user information."""
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(f"{GRAPH_API_ENDPOINT}/me", headers=headers)
            if response.status_code == 200:
                return response.json()
        except:
            pass
        return None
    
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
                logging.error("Token expired or invalid")
                return None
            elif response.status_code == 403:
                logging.error("Insufficient permissions")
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
    
    def process_messages(self, days_back=7):
        """Process messages from the authenticated user's mailbox."""
        try:
            print(f"\nProcessing emails from the last {days_back} days...")
            
            # Calculate date filter
            start_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime('%Y-%m-%dT%H:%M:%SZ')
            
            # First, try to get sent items
            print("Fetching sent items...")
            sent_url = f"{GRAPH_API_ENDPOINT}/me/mailFolders/sentItems/messages"
            sent_params = {
                '$filter': f"sentDateTime ge {start_date}",
                '$select': 'toRecipients,ccRecipients,bccRecipients,sentDateTime',
                '$top': 100
            }
            
            message_count = 0
            page_count = 0
            
            # Process sent items
            url = sent_url
            while url and page_count < 5:  # Limit pages for testing
                page_count += 1
                result = self.make_graph_request(url, sent_params if url == sent_url else None)
                
                if result and 'value' in result:
                    for message in result['value']:
                        message_count += 1
                        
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
                    
                    url = result.get('@odata.nextLink')
                else:
                    break
            
            print(f"  Processed {message_count} sent messages")
            
            # Now get inbox items
            print("Fetching inbox items...")
            inbox_url = f"{GRAPH_API_ENDPOINT}/me/messages"
            inbox_params = {
                '$filter': f"receivedDateTime ge {start_date}",
                '$select': 'sender,from,receivedDateTime',
                '$top': 100
            }
            
            inbox_count = 0
            page_count = 0
            url = inbox_url
            
            while url and page_count < 5:  # Limit pages for testing
                page_count += 1
                result = self.make_graph_request(url, inbox_params if url == inbox_url else None)
                
                if result and 'value' in result:
                    for message in result['value']:
                        inbox_count += 1
                        
                        # Process sender (received emails)
                        sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                        sender_domain = self.extract_domain(sender)
                        if sender_domain and sender_domain != self.org_domain:
                            self.received_domains[sender_domain] += 1
                    
                    url = result.get('@odata.nextLink')
                else:
                    break
            
            print(f"  Processed {inbox_count} received messages")
            print(f"\n  Total messages processed: {message_count + inbox_count}")
            
            return message_count + inbox_count
            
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
        
        if self.sent_domains:
            print(f"\nDomains you send emails to (Top 20):")
            print("-" * 40)
            for domain, count in sorted(self.sent_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
                print(f"  {domain}: {count} emails")
        else:
            print("\nNo sent domains found.")
        
        if self.received_domains:
            print(f"\nDomains sending emails to you (Top 20):")
            print("-" * 40)
            for domain, count in sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
                print(f"  {domain}: {count} emails")
        else:
            print("\nNo received domains found.")
        
        print("\n" + "="*60)
        print(f"Total unique domains you send to: {len(self.sent_domains)}")
        print(f"Total unique domains sending to you: {len(self.received_domains)}")
        print("="*60)

def main():
    print("\n" + "="*60)
    print("Microsoft 365 Email Domain Extractor")
    print("Device Code Flow Authentication")
    print("="*60)
    
    # Create extractor
    extractor = M365DomainExtractor()
    
    # Authenticate using device flow
    if not extractor.authenticate_device_flow():
        print("Authentication failed.")
        return
    
    print("\nAuthentication successful!")
    
    # Get extraction parameters
    try:
        days_back = int(input("\nHow many days back to analyze? (default: 7): ") or "7")
    except:
        days_back = 7
    
    # Process messages
    extractor.process_messages(days_back)
    
    # Display and save results
    extractor.display_summary()
    
    if extractor.sent_domains or extractor.received_domains:
        # Save to CSV
        print("\nSaving results to CSV files...")
        sent_file, received_file = extractor.save_results()
        print(f"Results saved to:")
        print(f"  - {sent_file}")
        print(f"  - {received_file}")
    else:
        print("\nNo domains found. This could mean:")
        print("1. No emails in the specified date range")
        print("2. Insufficient permissions (need Mail.Read)")
        print("3. The account doesn't have access to email")
    
    print("\nExtraction complete!")

if __name__ == '__main__':
    main()