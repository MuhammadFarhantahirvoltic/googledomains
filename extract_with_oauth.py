#!/usr/bin/env python3
"""
Microsoft 365 Domain Extractor using OAuth2
Attempts to extract domains using various authentication methods
"""

import requests
import base64
import json
from datetime import datetime, timedelta
from collections import defaultdict
import csv

class M365Extractor:
    def __init__(self):
        self.username = "awais@wowoutreachbloom.com"
        self.password = "70izJm7-zLWD"
        self.tenant = "wowoutreachbloom.com"
        self.sent_domains = defaultdict(int)
        self.received_domains = defaultdict(int)
        
    def try_basic_auth(self):
        """Try basic authentication with Exchange Web Services."""
        print("\nAttempting EWS Basic Authentication...")
        
        # EWS endpoint
        ews_url = f"https://outlook.office365.com/ews/exchange.asmx"
        
        # Create basic auth header
        credentials = f"{self.username}:{self.password}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        headers = {
            'Authorization': f'Basic {encoded_credentials}',
            'Content-Type': 'text/xml; charset=utf-8'
        }
        
        # EWS SOAP request to get messages
        soap_body = '''<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" 
               xmlns:m="http://schemas.microsoft.com/exchange/services/2006/messages" 
               xmlns:t="http://schemas.microsoft.com/exchange/services/2006/types" 
               xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Header>
    <t:RequestServerVersion Version="Exchange2016" />
  </soap:Header>
  <soap:Body>
    <m:FindItem Traversal="Shallow">
      <m:ItemShape>
        <t:BaseShape>IdOnly</t:BaseShape>
        <t:AdditionalProperties>
          <t:FieldURI FieldURI="message:From" />
          <t:FieldURI FieldURI="message:ToRecipients" />
          <t:FieldURI FieldURI="message:DateTimeReceived" />
        </t:AdditionalProperties>
      </m:ItemShape>
      <m:IndexedPageItemView MaxEntriesReturned="100" Offset="0" BasePoint="Beginning" />
      <m:ParentFolderIds>
        <t:DistinguishedFolderId Id="inbox" />
      </m:ParentFolderIds>
    </m:FindItem>
  </soap:Body>
</soap:Envelope>'''
        
        try:
            response = requests.post(ews_url, headers=headers, data=soap_body, timeout=30)
            print(f"EWS Response Code: {response.status_code}")
            
            if response.status_code == 200:
                print("Successfully connected to EWS!")
                # Parse response (would need XML parsing for real implementation)
                return True
            elif response.status_code == 401:
                print("Authentication failed. Credentials may be incorrect or Basic Auth disabled.")
            else:
                print(f"EWS connection failed: {response.status_code}")
                
        except Exception as e:
            print(f"EWS Error: {e}")
        
        return False
    
    def extract_with_token(self, access_token):
        """Extract domains using Graph API with access token."""
        print("\nExtracting email domains with Graph API...")
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        # Get messages with more results
        messages_url = "https://graph.microsoft.com/v1.0/me/messages"
        params = {
            '$select': 'sender,from,toRecipients,ccRecipients,bccRecipients,receivedDateTime',
            '$top': 999,  # Maximum allowed
            '$orderby': 'receivedDateTime desc'
        }
        
        try:
            response = requests.get(messages_url, headers=headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                messages = data.get('value', [])
                
                print(f"Found {len(messages)} messages")
                
                for message in messages:
                    # Process sender
                    sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                    if '@' in sender:
                        domain = sender.split('@')[1].lower()
                        if domain != self.tenant:
                            self.received_domains[domain] += 1
                    
                    # Process recipients
                    recipients = []
                    recipients.extend(message.get('toRecipients', []))
                    recipients.extend(message.get('ccRecipients', []))
                    
                    for recipient in recipients:
                        email = recipient.get('emailAddress', {}).get('address', '')
                        if '@' in email:
                            domain = email.split('@')[1].lower()
                            if domain != self.tenant:
                                self.sent_domains[domain] += 1
                
                # Also try to get sent items
                print("\nFetching sent items...")
                sent_url = "https://graph.microsoft.com/v1.0/me/mailFolders/sentItems/messages"
                sent_params = {
                    '$select': 'toRecipients,ccRecipients,bccRecipients,sentDateTime',
                    '$top': 999
                }
                
                sent_response = requests.get(sent_url, headers=headers, params=sent_params)
                if sent_response.status_code == 200:
                    sent_data = sent_response.json()
                    sent_messages = sent_data.get('value', [])
                    print(f"Found {len(sent_messages)} sent messages")
                    
                    for message in sent_messages:
                        # Process recipients
                        recipients = []
                        recipients.extend(message.get('toRecipients', []))
                        recipients.extend(message.get('ccRecipients', []))
                        recipients.extend(message.get('bccRecipients', []))
                        
                        for recipient in recipients:
                            email = recipient.get('emailAddress', {}).get('address', '')
                            if '@' in email:
                                domain = email.split('@')[1].lower()
                                if domain != self.tenant:
                                    self.sent_domains[domain] += 1
                
                # Try to get next page
                next_link = data.get('@odata.nextLink')
                page = 2
                while next_link and page <= 10:  # Increase to 10 pages
                    print(f"Fetching page {page}...")
                    response = requests.get(next_link, headers=headers)
                    if response.status_code == 200:
                        data = response.json()
                        messages = data.get('value', [])
                        
                        for message in messages:
                            # Process sender
                            sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                            if '@' in sender:
                                domain = sender.split('@')[1].lower()
                                if domain != self.tenant:
                                    self.received_domains[domain] += 1
                            
                            # Process recipients
                            recipients = []
                            recipients.extend(message.get('toRecipients', []))
                            recipients.extend(message.get('ccRecipients', []))
                            
                            for recipient in recipients:
                                email = recipient.get('emailAddress', {}).get('address', '')
                                if '@' in email:
                                    domain = email.split('@')[1].lower()
                                    if domain != self.tenant:
                                        self.sent_domains[domain] += 1
                        
                        next_link = data.get('@odata.nextLink')
                        page += 1
                    else:
                        break
                
                return True
            else:
                print(f"Failed to get messages: {response.status_code}")
                if response.text:
                    print(f"Error: {response.text[:200]}")
                return False
                
        except Exception as e:
            print(f"Error extracting domains: {e}")
            return False
    
    def try_oauth_ropc(self):
        """Try Resource Owner Password Credentials flow."""
        print("\nAttempting OAuth2 ROPC flow...")
        
        # OAuth2 endpoint
        token_url = f"https://login.microsoftonline.com/{self.tenant}/oauth2/v2.0/token"
        
        # Try with different client IDs
        client_ids = [
            "d3590ed6-52b3-4102-aeff-aad2292ab01c",  # Microsoft Office
            "1fec8e78-bce4-4aaf-ab1b-5451cc387264",  # Teams
            "00000002-0000-0ff1-ce00-000000000000",  # Office 365 Exchange Online
        ]
        
        for client_id in client_ids:
            print(f"  Trying client ID: {client_id[:8]}...")
            
            data = {
                'grant_type': 'password',
                'username': self.username,
                'password': self.password,
                'client_id': client_id,
                'scope': 'https://graph.microsoft.com/.default offline_access'
            }
            
            try:
                response = requests.post(token_url, data=data, timeout=30)
                
                if response.status_code == 200:
                    token_data = response.json()
                    print(f"    Success! Got access token")
                    access_token = token_data.get('access_token')
                    self.extract_with_token(access_token)
                    return access_token
                else:
                    error_data = response.json() if response.text else {}
                    error = error_data.get('error_description', 'Unknown error')
                    print(f"    Failed: {error[:50]}...")
                    
            except Exception as e:
                print(f"    Error: {e}")
        
        return None
    
    def try_legacy_auth(self):
        """Try legacy authentication protocols."""
        print("\nAttempting legacy authentication...")
        
        # Try IMAP
        print("Testing IMAP connection...")
        import imaplib
        
        try:
            # Connect to Outlook IMAP
            imap_server = "outlook.office365.com"
            imap = imaplib.IMAP4_SSL(imap_server, 993)
            
            # Try to login
            imap.login(self.username, self.password)
            print("IMAP login successful!")
            
            # Select inbox
            imap.select('INBOX')
            
            # Search for recent emails
            _, message_ids = imap.search(None, 'ALL')
            
            if message_ids[0]:
                print(f"Found {len(message_ids[0].split())} messages")
                
                # Process first 100 messages
                for msg_id in message_ids[0].split()[:100]:
                    _, msg_data = imap.fetch(msg_id, '(BODY[HEADER.FIELDS (FROM TO)])')
                    
                    if msg_data and msg_data[0]:
                        email_data = msg_data[0][1].decode('utf-8', errors='ignore')
                        
                        # Extract domains from FROM
                        if 'From:' in email_data:
                            from_line = email_data.split('From:')[1].split('\n')[0]
                            if '@' in from_line:
                                domain = from_line.split('@')[1].strip().split('>')[0]
                                if domain and domain != self.tenant:
                                    self.received_domains[domain] += 1
                        
                        # Extract domains from TO
                        if 'To:' in email_data:
                            to_line = email_data.split('To:')[1].split('\n')[0]
                            if '@' in to_line:
                                domain = to_line.split('@')[1].strip().split('>')[0]
                                if domain and domain != self.tenant:
                                    self.sent_domains[domain] += 1
            
            imap.close()
            imap.logout()
            return True
            
        except Exception as e:
            print(f"IMAP failed: {e}")
            return False
    
    def save_results(self):
        """Save extracted domains to CSV."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if self.sent_domains:
            sent_file = f'sent_domains_{timestamp}.csv'
            with open(sent_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['domain', 'count'])
                for domain, count in sorted(self.sent_domains.items(), key=lambda x: x[1], reverse=True):
                    writer.writerow([domain, count])
            print(f"\nSent domains saved to: {sent_file}")
        
        if self.received_domains:
            received_file = f'received_domains_{timestamp}.csv'
            with open(received_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['domain', 'count'])
                for domain, count in sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True):
                    writer.writerow([domain, count])
            print(f"Received domains saved to: {received_file}")
        
        # Display summary
        print("\n" + "="*60)
        print("EXTRACTION SUMMARY")
        print("="*60)
        
        if self.sent_domains:
            print("\nTop domains you send to:")
            for domain, count in sorted(self.sent_domains.items(), key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {domain}: {count}")
        
        if self.received_domains:
            print("\nTop domains sending to you:")
            for domain, count in sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {domain}: {count}")
        
        print(f"\nTotal unique sent domains: {len(self.sent_domains)}")
        print(f"Total unique received domains: {len(self.received_domains)}")

def main():
    print("="*60)
    print("Microsoft 365 Domain Extraction - Multi-Method Attempt")
    print("="*60)
    
    extractor = M365Extractor()
    
    # Try different authentication methods
    success = False
    
    # Method 1: Legacy IMAP
    if extractor.try_legacy_auth():
        success = True
    
    # Method 2: OAuth ROPC
    elif extractor.try_oauth_ropc():
        success = True
    
    # Method 3: EWS Basic Auth
    elif extractor.try_basic_auth():
        success = True
    
    if success and (extractor.sent_domains or extractor.received_domains):
        extractor.save_results()
    else:
        print("\n" + "="*60)
        print("AUTHENTICATION FAILED")
        print("="*60)
        print("\nAll automatic methods failed. Please use one of these manual methods:")
        print("\n1. Web Portal Method:")
        print("   - Go to: https://outlook.office365.com")
        print("   - Sign in with your credentials")
        print("   - Export emails manually")
        print("\n2. Admin Center Method:")
        print("   - Go to: https://admin.exchange.microsoft.com")
        print("   - Navigate to Mail flow > Message trace")
        print("   - Export the data")
        print("\n3. Graph Explorer:")
        print("   - Go to: https://developer.microsoft.com/graph/graph-explorer")
        print("   - Sign in and query your messages")

if __name__ == '__main__':
    main()