#!/usr/bin/env python3
"""Quick test of app registration"""

import json
import requests

# Load config
with open('azure_app_config.json', 'r') as f:
    config = json.load(f)

# Get token
print("Getting token...")
token_url = f"https://login.microsoftonline.com/{config['tenant_id']}/oauth2/v2.0/token"

data = {
    'grant_type': 'client_credentials',
    'client_id': config['client_id'],
    'client_secret': config['client_secret'],
    'scope': 'https://graph.microsoft.com/.default'
}

response = requests.post(token_url, data=data)

if response.status_code == 200:
    token = response.json().get('access_token')
    print("✓ Got token")
    
    # Test getting users
    headers = {'Authorization': f'Bearer {token}'}
    
    print("\nTesting API access...")
    
    # Get users
    users_response = requests.get(
        "https://graph.microsoft.com/v1.0/users?$top=5",
        headers=headers
    )
    
    if users_response.status_code == 200:
        users = users_response.json().get('value', [])
        print(f"✓ Can access users: Found {len(users)} users")
        
        # Try to get messages from first user
        if users:
            user_id = users[0].get('id')
            user_email = users[0].get('mail') or users[0].get('userPrincipalName')
            print(f"\nTrying to access mailbox of: {user_email}")
            
            msg_response = requests.get(
                f"https://graph.microsoft.com/v1.0/users/{user_id}/messages?$top=1",
                headers=headers
            )
            
            if msg_response.status_code == 200:
                print("✓ Can access user mailboxes!")
                messages = msg_response.json().get('value', [])
                print(f"  Found {len(messages)} messages")
            else:
                print(f"✗ Cannot access mailbox: {msg_response.status_code}")
                print(f"  Error: {msg_response.text[:200]}")
    else:
        print(f"✗ Cannot get users: {users_response.status_code}")
        print(f"  Error: {users_response.text[:200]}")
else:
    print(f"✗ Failed to get token: {response.status_code}")
    print(f"  Error: {response.text[:200]}")

print("\nApp registration status:")
print(f"  App ID: {config['client_id']}")
print(f"  Tenant: {config['tenant_id']}")
print(f"  Created: {config['created_date']}")