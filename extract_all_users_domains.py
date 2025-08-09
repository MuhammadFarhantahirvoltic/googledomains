#!/usr/bin/env python3
"""
Microsoft 365 Organization-Wide Domain Extractor
Extracts domains from ALL users in the organization
Requires admin privileges with appropriate permissions
"""

import requests
import json
import csv
import time
from datetime import datetime, timedelta
from collections import defaultdict
import concurrent.futures
from threading import Lock

# Global configuration
CONFIG = {
    'username': 'awais@wowoutreachbloom.com',
    'password': '70izJm7-zLWD',
    'tenant': 'wowoutreachbloom.com',
    'max_workers': 5,  # Number of parallel threads
    'messages_per_user': 100,  # Messages to check per user
    'rate_limit_delay': 0.1,  # Delay between API calls
}

# Thread-safe domain tracking
sent_domains = defaultdict(int)
received_domains = defaultdict(int)
domains_lock = Lock()

# Statistics
stats = {
    'total_users': 0,
    'processed_users': 0,
    'failed_users': 0,
    'total_messages': 0,
    'users_with_email': 0
}

def get_admin_token():
    """Get access token with admin privileges."""
    print("Authenticating as admin...")
    
    token_url = f"https://login.microsoftonline.com/{CONFIG['tenant']}/oauth2/v2.0/token"
    
    data = {
        'grant_type': 'password',
        'username': CONFIG['username'],
        'password': CONFIG['password'],
        'client_id': 'd3590ed6-52b3-4102-aeff-aad2292ab01c',  # Microsoft Office
        'scope': 'https://graph.microsoft.com/.default'
    }
    
    try:
        response = requests.post(token_url, data=data, timeout=30)
        
        if response.status_code == 200:
            token_data = response.json()
            print("Admin authentication successful!")
            return token_data.get('access_token')
        else:
            print(f"Authentication failed: {response.status_code}")
            if response.text:
                error = response.json().get('error_description', 'Unknown error')
                print(f"Error: {error}")
            return None
    except Exception as e:
        print(f"Authentication error: {e}")
        return None

def get_all_users(token):
    """Get all users in the organization."""
    print("\nFetching all users in the organization...")
    
    headers = {'Authorization': f'Bearer {token}'}
    users = []
    
    # Get users with pagination
    url = "https://graph.microsoft.com/v1.0/users"
    params = {
        '$select': 'id,mail,userPrincipalName,displayName',
        '$filter': 'accountEnabled eq true and mail ne null',
        '$top': 999
    }
    
    page = 1
    while url:
        try:
            print(f"  Fetching users page {page}...")
            
            if page == 1:
                response = requests.get(url, headers=headers, params=params, timeout=30)
            else:
                response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                batch_users = data.get('value', [])
                users.extend(batch_users)
                
                # Get next page
                url = data.get('@odata.nextLink')
                page += 1
                
                # Limit for testing
                if len(users) >= 1000:  # Process first 1000 users
                    print(f"  Limiting to first 1000 users for testing...")
                    break
            else:
                print(f"  Failed to get users: {response.status_code}")
                break
                
        except Exception as e:
            print(f"  Error fetching users: {e}")
            break
    
    print(f"Found {len(users)} active users with email addresses")
    return users

def process_user_messages(token, user_email, user_id, user_name):
    """Process messages for a single user."""
    headers = {'Authorization': f'Bearer {token}'}
    user_message_count = 0
    
    try:
        # Try to access user's messages
        url = f"https://graph.microsoft.com/v1.0/users/{user_id}/messages"
        params = {
            '$select': 'sender,toRecipients,ccRecipients',
            '$top': CONFIG['messages_per_user'],
            '$orderby': 'receivedDateTime desc'
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            messages = data.get('value', [])
            user_message_count = len(messages)
            
            if messages:
                with domains_lock:
                    stats['users_with_email'] += 1
                
                for message in messages:
                    # Process sender (received emails)
                    sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
                    if '@' in sender:
                        domain = sender.split('@')[1].lower()
                        if domain != CONFIG['tenant']:
                            with domains_lock:
                                received_domains[domain] += 1
                    
                    # Process recipients (sent emails)
                    recipients = []
                    recipients.extend(message.get('toRecipients', []))
                    recipients.extend(message.get('ccRecipients', []))
                    
                    for recipient in recipients:
                        email = recipient.get('emailAddress', {}).get('address', '')
                        if '@' in email:
                            domain = email.split('@')[1].lower()
                            if domain != CONFIG['tenant']:
                                with domains_lock:
                                    sent_domains[domain] += 1
            
            with domains_lock:
                stats['processed_users'] += 1
                stats['total_messages'] += user_message_count
            
            if user_message_count > 0:
                print(f"  ✓ {user_name}: {user_message_count} messages")
            
        elif response.status_code == 403:
            # No access to this user's mailbox
            with domains_lock:
                stats['failed_users'] += 1
        else:
            with domains_lock:
                stats['failed_users'] += 1
                
    except Exception as e:
        with domains_lock:
            stats['failed_users'] += 1
    
    # Rate limiting
    time.sleep(CONFIG['rate_limit_delay'])
    
    return user_message_count

def process_users_batch(token, users):
    """Process users in parallel batches."""
    print(f"\nProcessing {len(users)} users in parallel...")
    print("(Users with emails will be shown below)")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=CONFIG['max_workers']) as executor:
        futures = []
        
        for user in users:
            user_email = user.get('mail') or user.get('userPrincipalName')
            user_id = user.get('id')
            user_name = user.get('displayName', user_email)
            
            if user_email and user_id:
                future = executor.submit(process_user_messages, token, user_email, user_id, user_name)
                futures.append(future)
        
        # Wait for all to complete
        concurrent.futures.wait(futures)
    
    print(f"\nProcessing complete!")
    print(f"  Users processed: {stats['processed_users']}")
    print(f"  Users with emails: {stats['users_with_email']}")
    print(f"  Users failed/no access: {stats['failed_users']}")
    print(f"  Total messages analyzed: {stats['total_messages']}")

def save_results():
    """Save extraction results to CSV files."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Save sent domains
    if sent_domains:
        sent_file = f'org_sent_domains_{timestamp}.csv'
        with open(sent_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['domain', 'email_count', 'category'])
            
            # Categorize domains
            for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True):
                category = categorize_domain(domain)
                writer.writerow([domain, count, category])
        
        print(f"\nSent domains saved to: {sent_file}")
    
    # Save received domains
    if received_domains:
        received_file = f'org_received_domains_{timestamp}.csv'
        with open(received_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['domain', 'email_count', 'category'])
            
            for domain, count in sorted(received_domains.items(), key=lambda x: x[1], reverse=True):
                category = categorize_domain(domain)
                writer.writerow([domain, count, category])
        
        print(f"Received domains saved to: {received_file}")
    
    # Save summary report
    report_file = f'org_extraction_report_{timestamp}.txt'
    with open(report_file, 'w') as f:
        f.write("="*60 + "\n")
        f.write("MICROSOFT 365 ORGANIZATION DOMAIN EXTRACTION REPORT\n")
        f.write("="*60 + "\n\n")
        f.write(f"Organization: {CONFIG['tenant']}\n")
        f.write(f"Extraction Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Admin Account: {CONFIG['username']}\n\n")
        
        f.write("STATISTICS:\n")
        f.write("-"*40 + "\n")
        f.write(f"Total users in organization: {stats['total_users']}\n")
        f.write(f"Users successfully processed: {stats['processed_users']}\n")
        f.write(f"Users with email activity: {stats['users_with_email']}\n")
        f.write(f"Users failed/no access: {stats['failed_users']}\n")
        f.write(f"Total messages analyzed: {stats['total_messages']}\n\n")
        
        f.write("TOP 50 DOMAINS YOUR ORGANIZATION SENDS TO:\n")
        f.write("-"*40 + "\n")
        for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True)[:50]:
            f.write(f"{domain}: {count} emails\n")
        
        f.write("\nTOP 50 DOMAINS SENDING TO YOUR ORGANIZATION:\n")
        f.write("-"*40 + "\n")
        for domain, count in sorted(received_domains.items(), key=lambda x: x[1], reverse=True)[:50]:
            f.write(f"{domain}: {count} emails\n")
        
        f.write("\nSUMMARY:\n")
        f.write("-"*40 + "\n")
        f.write(f"Total unique domains sent to: {len(sent_domains)}\n")
        f.write(f"Total unique domains received from: {len(received_domains)}\n")
    
    print(f"Summary report saved to: {report_file}")

def categorize_domain(domain):
    """Categorize domain by type."""
    domain_lower = domain.lower()
    
    # Email providers
    if any(provider in domain_lower for provider in ['gmail', 'yahoo', 'outlook', 'hotmail', 'aol', 'protonmail']):
        return 'Email Provider'
    
    # Social media
    if any(social in domain_lower for social in ['facebook', 'twitter', 'linkedin', 'instagram']):
        return 'Social Media'
    
    # Cloud services
    if any(cloud in domain_lower for cloud in ['amazonaws', 'azure', 'google', 'microsoft', 'cloudflare']):
        return 'Cloud Service'
    
    # Education
    if domain_lower.endswith('.edu'):
        return 'Education'
    
    # Government
    if domain_lower.endswith('.gov'):
        return 'Government'
    
    return 'Business/Other'

def main():
    print("="*60)
    print("MICROSOFT 365 ORGANIZATION-WIDE DOMAIN EXTRACTOR")
    print("="*60)
    print(f"\nOrganization: {CONFIG['tenant']}")
    print(f"Admin: {CONFIG['username']}")
    print("-"*60)
    
    # Get admin token
    token = get_admin_token()
    if not token:
        print("\nFailed to authenticate. Please check credentials and permissions.")
        print("\nRequired permissions:")
        print("  - User.Read.All")
        print("  - Mail.Read.All or Mail.ReadBasic.All")
        print("  - Admin consent must be granted")
        return
    
    # Get all users
    users = get_all_users(token)
    if not users:
        print("\nNo users found or unable to access user list.")
        print("Please ensure the admin account has User.Read.All permission.")
        return
    
    stats['total_users'] = len(users)
    
    # Process users
    process_users_batch(token, users)
    
    # Display results
    print("\n" + "="*60)
    print("EXTRACTION RESULTS")
    print("="*60)
    
    if sent_domains:
        print(f"\nTOP 20 DOMAINS YOUR ORGANIZATION SENDS TO:")
        print("-"*40)
        for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain}: {count} emails")
    
    if received_domains:
        print(f"\nTOP 20 DOMAINS SENDING TO YOUR ORGANIZATION:")
        print("-"*40)
        for domain, count in sorted(received_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain}: {count} emails")
    
    print("\n" + "="*60)
    print(f"Total unique domains sent to: {len(sent_domains)}")
    print(f"Total unique domains received from: {len(received_domains)}")
    print("="*60)
    
    # Save results
    save_results()
    
    print("\n✅ Extraction complete!")

if __name__ == '__main__':
    main()