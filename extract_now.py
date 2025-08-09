#!/usr/bin/env python3

import json
import requests
import csv
from collections import defaultdict
from datetime import datetime

print('='*60)
print('EXTRACTING DOMAINS FROM ALL ORGANIZATION USERS')
print('='*60)

# Load config
with open('azure_app_config.json', 'r') as f:
    config = json.load(f)

# Get token
print('\nGetting access token...')
token_url = f"https://login.microsoftonline.com/{config['tenant_id']}/oauth2/v2.0/token"
response = requests.post(token_url, data={
    'grant_type': 'client_credentials',
    'client_id': config['client_id'],
    'client_secret': config['client_secret'],
    'scope': 'https://graph.microsoft.com/.default'
})

if response.status_code != 200:
    print('Failed to get token')
    exit()

token = response.json()['access_token']
headers = {'Authorization': f'Bearer {token}'}
print('✓ Authenticated')

# Get users
print('\nFetching users...')
users_url = 'https://graph.microsoft.com/v1.0/users?$select=id,mail,userPrincipalName,displayName&$top=100'
users_response = requests.get(users_url, headers=headers)

if users_response.status_code != 200:
    print('Failed to get users')
    exit()

users = users_response.json()['value']
print(f'✓ Found {len(users)} users')

# Process users
print('\nProcessing user mailboxes...')
all_sent = defaultdict(int)
all_received = defaultdict(int)
total_messages = 0
users_with_email = 0

for i, user in enumerate(users[:50], 1):  # Process first 50 users
    try:
        user_id = user['id']
        user_name = user.get('displayName', user.get('mail', 'Unknown'))
        
        # Get messages
        msg_url = f'https://graph.microsoft.com/v1.0/users/{user_id}/messages?$select=sender,toRecipients&$top=25'
        msg_response = requests.get(msg_url, headers=headers, timeout=5)
        
        if msg_response.status_code == 200:
            messages = msg_response.json().get('value', [])
            
            if messages:
                users_with_email += 1
                total_messages += len(messages)
                
                for msg in messages:
                    # Sender
                    sender = msg.get('sender', {}).get('emailAddress', {}).get('address', '')
                    if '@' in sender:
                        domain = sender.split('@')[1].lower()
                        if 'wowoutreachbloom' not in domain and 'onmicrosoft' not in domain:
                            all_received[domain] += 1
                    
                    # Recipients
                    for recip in msg.get('toRecipients', []):
                        email = recip.get('emailAddress', {}).get('address', '')
                        if '@' in email:
                            domain = email.split('@')[1].lower()
                            if 'wowoutreachbloom' not in domain and 'onmicrosoft' not in domain:
                                all_sent[domain] += 1
                
                print(f'  ✓ {user_name}: {len(messages)} messages')
    except:
        pass
    
    if i % 10 == 0:
        print(f'  Progress: {i}/{len(users[:50])}...')

# Results
print('\n' + '='*60)
print('RESULTS')
print('='*60)

print(f'\nProcessed {users_with_email} users with email')
print(f'Total messages analyzed: {total_messages}')

if all_sent:
    print(f'\n📤 TOP DOMAINS SENT TO:')
    for domain, count in sorted(all_sent.items(), key=lambda x: x[1], reverse=True)[:15]:
        print(f'  {domain:30} {count}')

if all_received:
    print(f'\n📥 TOP DOMAINS RECEIVED FROM:')
    for domain, count in sorted(all_received.items(), key=lambda x: x[1], reverse=True)[:15]:
        print(f'  {domain:30} {count}')

# Save results
timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

if all_sent:
    with open(f'org_sent_{timestamp}.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['domain', 'count'])
        for domain, count in sorted(all_sent.items(), key=lambda x: x[1], reverse=True):
            writer.writerow([domain, count])
    print(f'\n✓ Sent domains saved: org_sent_{timestamp}.csv')

if all_received:
    with open(f'org_received_{timestamp}.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['domain', 'count'])
        for domain, count in sorted(all_received.items(), key=lambda x: x[1], reverse=True):
            writer.writerow([domain, count])
    print(f'✓ Received domains saved: org_received_{timestamp}.csv')

print(f'\nTotal unique sent domains: {len(all_sent)}')
print(f'Total unique received domains: {len(all_received)}')
print('\n✅ Extraction complete!')