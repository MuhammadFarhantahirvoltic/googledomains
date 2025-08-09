#!/usr/bin/env python3
"""
Final extraction script - Gets domains from all organization users
"""

import json
import csv
import requests
from datetime import datetime
from collections import defaultdict
import time

# Load app config
with open('azure_app_config.json', 'r') as f:
    config = json.load(f)

# Statistics
all_sent_domains = defaultdict(int)
all_received_domains = defaultdict(int)
total_messages = 0
users_processed = 0
users_with_email = 0

def get_token():
    """Get app token."""
    token_url = f"https://login.microsoftonline.com/{config['tenant_id']}/oauth2/v2.0/token"
    
    data = {
        'grant_type': 'client_credentials',
        'client_id': config['client_id'],
        'client_secret': config['client_secret'],
        'scope': 'https://graph.microsoft.com/.default'
    }
    
    response = requests.post(token_url, data=data)
    
    if response.status_code == 200:
        return response.json().get('access_token')
    return None

def main():
    global total_messages, users_processed, users_with_email
    
    print("="*60)
    print("FINAL DOMAIN EXTRACTION FROM ALL USERS")
    print("="*60)
    
    # Get token
    print("\nAuthenticating...")
    token = get_token()
    if not token:
        print("Failed to authenticate")
        return
    
    print("✓ Authenticated successfully")
    
    headers = {'Authorization': f'Bearer {token}'}
    org_domain = 'wowoutreachbloom.com'
    
    # Get all users
    print("\nFetching all users...")
    users = []
    url = "https://graph.microsoft.com/v1.0/users"
    params = {
        '$select': 'id,mail,userPrincipalName,displayName',
        '$top': 999
    }
    
    page = 1
    while url and page <= 10:  # Limit pages
        try:
            if page == 1:
                response = requests.get(url, headers=headers, params=params, timeout=30)
            else:
                response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                batch = data.get('value', [])
                users.extend(batch)
                print(f"  Page {page}: {len(batch)} users (Total: {len(users)})")
                
                url = data.get('@odata.nextLink')
                page += 1
                
                # Limit for manageable processing
                if len(users) >= 1000:
                    print("  Limiting to 1000 users")
                    break
            else:
                break
        except Exception as e:
            print(f"  Error: {e}")
            break
    
    print(f"\n✓ Found {len(users)} users to process")
    
    # Process each user
    print("\nProcessing user mailboxes...")
    print("(Showing users with email activity)")
    
    for i, user in enumerate(users, 1):
        user_id = user.get('id')
        user_email = user.get('mail') or user.get('userPrincipalName')
        user_name = user.get('displayName', user_email)
        
        if not user_id:
            continue
        
        try:
            # Get user's messages
            msg_url = f"https://graph.microsoft.com/v1.0/users/{user_id}/messages"
            msg_params = {
                '$select': 'sender,toRecipients,ccRecipients',
                '$top': 50  # Get 50 messages per user
            }
            
            msg_response = requests.get(msg_url, headers=headers, params=msg_params, timeout=5)
            
            if msg_response.status_code == 200:
                messages = msg_response.json().get('value', [])
                
                if messages:
                    users_with_email += 1
                    total_messages += len(messages)
                    
                    # Process messages
                    for message in messages:
                        # Sender domain
                        sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                        if '@' in sender:
                            domain = sender.split('@')[1].lower()
                            if domain != org_domain and 'onmicrosoft' not in domain:
                                all_received_domains[domain] += 1
                        
                        # Recipient domains
                        recipients = message.get('toRecipients', []) + message.get('ccRecipients', [])
                        for recipient in recipients:
                            email = recipient.get('emailAddress', {}).get('address', '')
                            if '@' in email:
                                domain = email.split('@')[1].lower()
                                if domain != org_domain and 'onmicrosoft' not in domain:
                                    all_sent_domains[domain] += 1
                    
                    print(f"  ✓ {user_name}: {len(messages)} messages")
                
                users_processed += 1
                
        except Exception as e:
            # Silently skip users we can't access
            pass
        
        # Progress indicator
        if i % 100 == 0:
            print(f"  Progress: {i}/{len(users)} users checked...")
        
        # Small delay to avoid rate limiting
        if i % 10 == 0:
            time.sleep(0.1)
    
    # Save and display results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    print("\n" + "="*60)
    print("EXTRACTION COMPLETE")
    print("="*60)
    
    print(f"\nStatistics:")
    print(f"  Total users in org: {len(users)}")
    print(f"  Users processed: {users_processed}")
    print(f"  Users with emails: {users_with_email}")
    print(f"  Total messages analyzed: {total_messages}")
    
    # Save sent domains
    if all_sent_domains:
        sent_file = f'final_sent_domains_{timestamp}.csv'
        with open(sent_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'count'])
            for rank, (domain, count) in enumerate(sorted(all_sent_domains.items(), key=lambda x: x[1], reverse=True), 1):
                writer.writerow([rank, domain, count])
        
        print(f"\n📤 TOP 20 DOMAINS YOUR ORGANIZATION SENDS TO:")
        print("-"*50)
        for domain, count in sorted(all_sent_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain:35} {count:5} emails")
        
        print(f"\n✓ Full list saved: {sent_file}")
    
    # Save received domains
    if all_received_domains:
        received_file = f'final_received_domains_{timestamp}.csv'
        with open(received_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'count'])
            for rank, (domain, count) in enumerate(sorted(all_received_domains.items(), key=lambda x: x[1], reverse=True), 1):
                writer.writerow([rank, domain, count])
        
        print(f"\n📥 TOP 20 DOMAINS SENDING TO YOUR ORGANIZATION:")
        print("-"*50)
        for domain, count in sorted(all_received_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain:35} {count:5} emails")
        
        print(f"\n✓ Full list saved: {received_file}")
    
    print(f"\n📊 SUMMARY:")
    print(f"  Unique domains sent to: {len(all_sent_domains)}")
    print(f"  Unique domains received from: {len(all_received_domains)}")
    
    # Create summary report
    report_file = f'final_report_{timestamp}.txt'
    with open(report_file, 'w') as f:
        f.write("MICROSOFT 365 DOMAIN EXTRACTION REPORT\n")
        f.write("="*60 + "\n\n")
        f.write(f"Organization: {config['tenant_id']}\n")
        f.write(f"Date: {datetime.now()}\n")
        f.write(f"App ID: {config['client_id']}\n\n")
        
        f.write("STATISTICS:\n")
        f.write(f"  Total users: {len(users)}\n")
        f.write(f"  Users processed: {users_processed}\n")
        f.write(f"  Users with emails: {users_with_email}\n")
        f.write(f"  Messages analyzed: {total_messages}\n\n")
        
        f.write("ALL DOMAINS SENT TO:\n")
        for domain, count in sorted(all_sent_domains.items(), key=lambda x: x[1], reverse=True):
            f.write(f"  {domain}: {count}\n")
        
        f.write("\nALL DOMAINS RECEIVED FROM:\n")
        for domain, count in sorted(all_received_domains.items(), key=lambda x: x[1], reverse=True):
            f.write(f"  {domain}: {count}\n")
    
    print(f"\n✓ Full report saved: {report_file}")
    print("\n✅ Domain extraction complete!")

if __name__ == '__main__':
    main()