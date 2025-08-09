#!/usr/bin/env python3
"""
Direct extraction from all users using the created app registration
"""

import json
import csv
import requests
from datetime import datetime
from collections import defaultdict
import concurrent.futures

# Load app config
with open('azure_app_config.json', 'r') as f:
    config = json.load(f)

TENANT_ID = config['tenant_id']
CLIENT_ID = config['client_id']
CLIENT_SECRET = config['client_secret']

# Global tracking
sent_domains = defaultdict(int)
received_domains = defaultdict(int)
org_domains = {'wowoutreachbloom.com', 'onmicrosoft.com'}

stats = {
    'total_users': 0,
    'processed_users': 0,
    'users_with_email': 0,
    'total_messages': 0
}

def get_app_token():
    """Get app-only access token."""
    print("Getting app token...")
    
    token_url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
    
    data = {
        'grant_type': 'client_credentials',
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
        'scope': 'https://graph.microsoft.com/.default'
    }
    
    response = requests.post(token_url, data=data)
    
    if response.status_code == 200:
        print("✓ Got app token")
        return response.json().get('access_token')
    else:
        print(f"Failed to get token: {response.status_code}")
        return None

def get_all_users(token):
    """Get all users in organization."""
    print("\nFetching all users...")
    headers = {'Authorization': f'Bearer {token}'}
    
    users = []
    url = "https://graph.microsoft.com/v1.0/users"
    params = {
        '$select': 'id,mail,userPrincipalName,displayName',
        '$filter': 'accountEnabled eq true',
        '$top': 999
    }
    
    page = 1
    while url:
        print(f"  Getting users page {page}...")
        
        if page == 1:
            response = requests.get(url, headers=headers, params=params)
        else:
            response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            batch = data.get('value', [])
            users.extend(batch)
            
            # Limit for testing
            if len(users) >= 500:
                print(f"  Limiting to 500 users for this run")
                break
            
            url = data.get('@odata.nextLink')
            page += 1
        else:
            print(f"  Error: {response.status_code}")
            break
    
    print(f"✓ Found {len(users)} users")
    return users

def process_user(token, user):
    """Process a single user's messages."""
    headers = {'Authorization': f'Bearer {token}'}
    
    user_id = user.get('id')
    user_email = user.get('mail') or user.get('userPrincipalName')
    user_name = user.get('displayName', user_email)
    
    local_sent = defaultdict(int)
    local_received = defaultdict(int)
    message_count = 0
    
    try:
        # Get user's messages
        url = f"https://graph.microsoft.com/v1.0/users/{user_id}/messages"
        params = {
            '$select': 'sender,toRecipients,ccRecipients',
            '$top': 100,
            '$orderby': 'receivedDateTime desc'
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            messages = data.get('value', [])
            message_count = len(messages)
            
            for message in messages:
                # Process sender
                sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                if '@' in sender:
                    domain = sender.split('@')[1].lower()
                    if domain not in org_domains:
                        local_received[domain] += 1
                
                # Process recipients
                for recipient in message.get('toRecipients', []) + message.get('ccRecipients', []):
                    email = recipient.get('emailAddress', {}).get('address', '')
                    if '@' in email:
                        domain = email.split('@')[1].lower()
                        if domain not in org_domains:
                            local_sent[domain] += 1
            
            if message_count > 0:
                print(f"  ✓ {user_name}: {message_count} messages")
                return local_sent, local_received, message_count
    except:
        pass
    
    return {}, {}, 0

def main():
    print("="*60)
    print("EXTRACTING DOMAINS FROM ALL USERS")
    print("="*60)
    
    # Get token
    token = get_app_token()
    if not token:
        print("Failed to authenticate")
        return
    
    # Get users
    users = get_all_users(token)
    stats['total_users'] = len(users)
    
    if not users:
        print("No users found")
        return
    
    # Process users in parallel
    print(f"\nProcessing {len(users)} users...")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(process_user, token, user) for user in users]
        
        for future in concurrent.futures.as_completed(futures):
            try:
                user_sent, user_received, msg_count = future.result()
                
                if msg_count > 0:
                    stats['processed_users'] += 1
                    stats['total_messages'] += msg_count
                    
                    if user_sent or user_received:
                        stats['users_with_email'] += 1
                    
                    # Aggregate domains
                    for domain, count in user_sent.items():
                        sent_domains[domain] += count
                    for domain, count in user_received.items():
                        received_domains[domain] += count
                        
            except:
                pass
    
    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    print("\n" + "="*60)
    print("RESULTS")
    print("="*60)
    
    print(f"\nStatistics:")
    print(f"  Total users: {stats['total_users']}")
    print(f"  Users processed: {stats['processed_users']}")
    print(f"  Users with email: {stats['users_with_email']}")
    print(f"  Total messages: {stats['total_messages']}")
    
    if sent_domains:
        sent_file = f'all_users_sent_{timestamp}.csv'
        with open(sent_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'count'])
            for rank, (domain, count) in enumerate(sorted(sent_domains.items(), key=lambda x: x[1], reverse=True), 1):
                writer.writerow([rank, domain, count])
        
        print(f"\n📤 TOP DOMAINS SENT TO:")
        for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True)[:15]:
            print(f"  {domain:30} {count:5}")
        
        print(f"\n✓ Sent domains saved: {sent_file}")
    
    if received_domains:
        received_file = f'all_users_received_{timestamp}.csv'
        with open(received_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'count'])
            for rank, (domain, count) in enumerate(sorted(received_domains.items(), key=lambda x: x[1], reverse=True), 1):
                writer.writerow([rank, domain, count])
        
        print(f"\n📥 TOP DOMAINS RECEIVED FROM:")
        for domain, count in sorted(received_domains.items(), key=lambda x: x[1], reverse=True)[:15]:
            print(f"  {domain:30} {count:5}")
        
        print(f"\n✓ Received domains saved: {received_file}")
    
    print(f"\nTotal unique sent domains: {len(sent_domains)}")
    print(f"Total unique received domains: {len(received_domains)}")

if __name__ == '__main__':
    main()