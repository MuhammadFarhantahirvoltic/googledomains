#!/usr/bin/env python3
import os
import csv
import json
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
        self.org_domain = None
        self.sent_domains = defaultdict(int)
        self.received_domains = defaultdict(int)
        
    def authenticate_interactive(self):
        """Authenticate using interactive browser flow."""
        try:
            # Create app registration instructions
            print("\n" + "="*60)
            print("AUTHENTICATION SETUP REQUIRED")
            print("="*60)
            print("\nTo extract domains from Microsoft 365, you need to:")
            print("\n1. Go to: https://portal.azure.com")
            print("2. Navigate to: Azure Active Directory > App registrations")
            print("3. Click: New registration")
            print("4. Enter:")
            print("   - Name: Email Domain Extractor")
            print("   - Supported account types: Single tenant")
            print("   - Redirect URI: http://localhost:8400")
            print("5. After creation, copy the Application (client) ID")
            print("6. Go to: API permissions > Add permission > Microsoft Graph")
            print("7. Add Delegated permissions:")
            print("   - Mail.Read")
            print("   - User.Read")
            print("8. Click: Grant admin consent")
            print("\n" + "="*60)
            
            client_id = input("\nEnter your Application (client) ID: ").strip()
            tenant = input("Enter your tenant domain (e.g., wowoutreachbloom.com): ").strip()
            
            if not client_id or not tenant:
                print("Client ID and tenant are required!")
                return False
            
            self.org_domain = tenant
            authority = f"https://login.microsoftonline.com/{tenant}"
            
            # Create public client
            app = msal.PublicClientApplication(
                client_id,
                authority=authority
            )
            
            # Interactive authentication
            scopes = ['Mail.Read', 'User.Read']
            
            result = app.acquire_token_interactive(
                scopes=scopes,
                port=8400
            )
            
            if "access_token" in result:
                self.access_token = result['access_token']
                logging.info("Successfully authenticated")
                return True
            else:
                error = result.get('error_description', result.get('error', 'Unknown error'))
                logging.error(f"Authentication failed: {error}")
                return False
                
        except Exception as e:
            logging.error(f"Authentication error: {e}")
            return False
    
    def authenticate_with_credentials(self, tenant_id, client_id, client_secret):
        """Authenticate using client credentials (app-only)."""
        try:
            authority = f"https://login.microsoftonline.com/{tenant_id}"
            
            app = msal.ConfidentialClientApplication(
                client_id,
                authority=authority,
                client_credential=client_secret
            )
            
            scopes = ['https://graph.microsoft.com/.default']
            
            result = app.acquire_token_for_client(scopes=scopes)
            
            if "access_token" in result:
                self.access_token = result['access_token']
                logging.info("Successfully authenticated with app credentials")
                return True
            else:
                error = result.get('error_description', result.get('error', 'Unknown error'))
                logging.error(f"Authentication failed: {error}")
                return False
                
        except Exception as e:
            logging.error(f"Authentication error: {e}")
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
            
            # Build URL for messages
            url = f"{GRAPH_API_ENDPOINT}/me/messages"
            params = {
                '$filter': f"receivedDateTime ge {start_date}",
                '$select': 'sender,from,toRecipients,ccRecipients,bccRecipients,receivedDateTime',
                '$top': 100,
                '$orderby': 'receivedDateTime desc'
            }
            
            message_count = 0
            page_count = 0
            
            while url:
                page_count += 1
                print(f"  Fetching page {page_count}...")
                
                result = self.make_graph_request(url, params if page_count == 1 else None)
                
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
                    
                    # Limit pages for testing
                    if page_count >= 10:
                        print(f"  Processed {page_count} pages. Stopping for testing...")
                        break
                else:
                    break
            
            print(f"\n  Total messages processed: {message_count}")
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
    print("Simple Interactive Version")
    print("="*60)
    
    # Create extractor
    extractor = M365DomainExtractor()
    
    print("\nAuthentication Options:")
    print("1. Interactive browser authentication (recommended)")
    print("2. App-only authentication (requires app registration with secret)")
    
    auth_choice = input("\nSelect authentication method (1 or 2): ").strip() or "1"
    
    if auth_choice == "2":
        # App-only authentication
        print("\nFor app-only authentication, you need:")
        print("1. An app registration with a client secret")
        print("2. Application permissions: Mail.Read.All")
        print("3. Admin consent granted")
        
        tenant_id = input("\nEnter Tenant ID: ").strip()
        client_id = input("Enter Client ID: ").strip()
        client_secret = input("Enter Client Secret: ").strip()
        
        if not extractor.authenticate_with_credentials(tenant_id, client_id, client_secret):
            print("Authentication failed.")
            return
        
        # Set org domain
        extractor.org_domain = input("Enter your organization domain (e.g., company.com): ").strip()
    else:
        # Interactive authentication
        if not extractor.authenticate_interactive():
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
    
    print("\nExtraction complete!")

if __name__ == '__main__':
    main()