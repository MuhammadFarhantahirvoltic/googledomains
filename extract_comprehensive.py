#!/usr/bin/env python3
"""
Comprehensive Microsoft 365 Domain Extractor
Fetches emails from all folders and extracts domains
"""

import requests
import json
from datetime import datetime, timedelta
from collections import defaultdict
import csv

def get_token():
    """Get access token using ROPC flow."""
    print("Authenticating...")
    
    token_url = "https://login.microsoftonline.com/wowoutreachbloom.com/oauth2/v2.0/token"
    
    data = {
        'grant_type': 'password',
        'username': 'awais@wowoutreachbloom.com',
        'password': '70izJm7-zLWD',
        'client_id': 'd3590ed6-52b3-4102-aeff-aad2292ab01c',  # Microsoft Office
        'scope': 'https://graph.microsoft.com/.default offline_access'
    }
    
    response = requests.post(token_url, data=data)
    
    if response.status_code == 200:
        token_data = response.json()
        print("Authentication successful!")
        return token_data.get('access_token')
    else:
        print(f"Authentication failed: {response.status_code}")
        return None

def get_all_folders(token):
    """Get all mail folders."""
    headers = {'Authorization': f'Bearer {token}'}
    
    url = "https://graph.microsoft.com/v1.0/me/mailFolders"
    params = {'$top': 100}
    
    folders = []
    
    try:
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 200:
            data = response.json()
            folders = data.get('value', [])
            
            # Get child folders
            for folder in folders[:]:
                child_url = f"https://graph.microsoft.com/v1.0/me/mailFolders/{folder['id']}/childFolders"
                child_response = requests.get(child_url, headers=headers)
                if child_response.status_code == 200:
                    child_data = child_response.json()
                    folders.extend(child_data.get('value', []))
    except Exception as e:
        print(f"Error getting folders: {e}")
    
    return folders

def extract_domains_from_folder(token, folder_id, folder_name, sent_domains, received_domains):
    """Extract domains from a specific folder."""
    headers = {'Authorization': f'Bearer {token}'}
    org_domain = 'wowoutreachbloom.com'
    
    url = f"https://graph.microsoft.com/v1.0/me/mailFolders/{folder_id}/messages"
    params = {
        '$select': 'sender,from,toRecipients,ccRecipients,bccRecipients',
        '$top': 999
    }
    
    message_count = 0
    
    try:
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 200:
            data = response.json()
            messages = data.get('value', [])
            message_count = len(messages)
            
            for message in messages:
                # Process sender
                sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                if '@' in sender:
                    domain = sender.split('@')[1].lower()
                    if domain != org_domain:
                        received_domains[domain] += 1
                
                # Process recipients
                recipients = []
                recipients.extend(message.get('toRecipients', []))
                recipients.extend(message.get('ccRecipients', []))
                recipients.extend(message.get('bccRecipients', []))
                
                for recipient in recipients:
                    email = recipient.get('emailAddress', {}).get('address', '')
                    if '@' in email:
                        domain = email.split('@')[1].lower()
                        if domain != org_domain:
                            sent_domains[domain] += 1
    except Exception as e:
        print(f"  Error: {e}")
    
    return message_count

def main():
    print("="*60)
    print("Comprehensive Microsoft 365 Domain Extraction")
    print("="*60)
    
    # Get token
    token = get_token()
    if not token:
        print("Failed to authenticate. Exiting.")
        return
    
    # Initialize domain tracking
    sent_domains = defaultdict(int)
    received_domains = defaultdict(int)
    
    # Get all folders
    print("\nFetching all mail folders...")
    folders = get_all_folders(token)
    print(f"Found {len(folders)} folders")
    
    # Process each folder
    total_messages = 0
    for folder in folders:
        folder_name = folder.get('displayName', 'Unknown')
        folder_id = folder.get('id')
        
        print(f"\nProcessing folder: {folder_name}")
        count = extract_domains_from_folder(token, folder_id, folder_name, sent_domains, received_domains)
        print(f"  Found {count} messages")
        total_messages += count
    
    # Also try direct message endpoint
    print("\nFetching from main messages endpoint...")
    headers = {'Authorization': f'Bearer {token}'}
    
    # Try different date ranges
    for days_back in [7, 30, 90, 365]:
        start_date = (datetime.utcnow() - timedelta(days=days_back)).strftime('%Y-%m-%dT%H:%M:%SZ')
        
        url = "https://graph.microsoft.com/v1.0/me/messages"
        params = {
            '$filter': f"receivedDateTime ge {start_date}",
            '$select': 'sender,toRecipients',
            '$top': 100
        }
        
        try:
            response = requests.get(url, headers=headers, params=params)
            if response.status_code == 200:
                data = response.json()
                messages = data.get('value', [])
                if messages:
                    print(f"  Found {len(messages)} messages from last {days_back} days")
                    total_messages += len(messages)
                    
                    for message in messages:
                        # Process sender
                        sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                        if '@' in sender:
                            domain = sender.split('@')[1].lower()
                            if domain != 'wowoutreachbloom.com':
                                received_domains[domain] += 1
                        
                        # Process recipients
                        for recipient in message.get('toRecipients', []):
                            email = recipient.get('emailAddress', {}).get('address', '')
                            if '@' in email:
                                domain = email.split('@')[1].lower()
                                if domain != 'wowoutreachbloom.com':
                                    sent_domains[domain] += 1
                    break
        except:
            pass
    
    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    print("\n" + "="*60)
    print("EXTRACTION COMPLETE")
    print("="*60)
    print(f"\nTotal messages processed: {total_messages}")
    
    if sent_domains:
        sent_file = f'comprehensive_sent_{timestamp}.csv'
        with open(sent_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['domain', 'count'])
            for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True):
                writer.writerow([domain, count])
        
        print(f"\nTop domains you send to:")
        for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {domain}: {count}")
        print(f"\nSent domains saved to: {sent_file}")
    else:
        print("\nNo sent domains found")
    
    if received_domains:
        received_file = f'comprehensive_received_{timestamp}.csv'
        with open(received_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['domain', 'count'])
            for domain, count in sorted(received_domains.items(), key=lambda x: x[1], reverse=True):
                writer.writerow([domain, count])
        
        print(f"\nTop domains sending to you:")
        for domain, count in sorted(received_domains.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {domain}: {count}")
        print(f"\nReceived domains saved to: {received_file}")
    else:
        print("\nNo received domains found")
    
    print(f"\nTotal unique sent domains: {len(sent_domains)}")
    print(f"Total unique received domains: {len(received_domains)}")

if __name__ == '__main__':
    main()