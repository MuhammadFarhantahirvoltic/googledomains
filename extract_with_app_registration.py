#!/usr/bin/env python3
"""
Microsoft 365 Organization-Wide Domain Extractor
Using App Registration with Application Permissions
This will extract domains from ALL users in your organization
"""

import os
import json
import csv
import time
import requests
from datetime import datetime, timedelta
from collections import defaultdict
import concurrent.futures
from threading import Lock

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

def load_app_config():
    """Load Azure app configuration."""
    config_file = 'azure_app_config.json'
    
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            return json.load(f)
    else:
        print("\nApp configuration not found. Please create azure_app_config.json")
        print("\nEnter your Azure App Registration details:")
        
        config = {
            'tenant_id': input("Tenant ID: ").strip(),
            'client_id': input("Client ID (Application ID): ").strip(),
            'client_secret': input("Client Secret: ").strip()
        }
        
        # Save for future use
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"\nConfiguration saved to {config_file}")
        return config

def get_app_token(config):
    """Get access token using app-only authentication."""
    print("\nAuthenticating with Azure AD...")
    
    token_url = f"https://login.microsoftonline.com/{config['tenant_id']}/oauth2/v2.0/token"
    
    data = {
        'grant_type': 'client_credentials',
        'client_id': config['client_id'],
        'client_secret': config['client_secret'],
        'scope': 'https://graph.microsoft.com/.default'
    }
    
    try:
        response = requests.post(token_url, data=data, timeout=30)
        
        if response.status_code == 200:
            token_data = response.json()
            print("✓ Authentication successful!")
            return token_data.get('access_token')
        else:
            print(f"✗ Authentication failed: {response.status_code}")
            if response.text:
                error = response.json().get('error_description', 'Unknown error')
                print(f"Error: {error}")
            return None
    except Exception as e:
        print(f"✗ Authentication error: {e}")
        return None

def get_organization_info(token):
    """Get organization information."""
    headers = {'Authorization': f'Bearer {token}'}
    
    try:
        # Get organization details
        response = requests.get('https://graph.microsoft.com/v1.0/organization', headers=headers)
        if response.status_code == 200:
            data = response.json()
            if data.get('value'):
                org = data['value'][0]
                return {
                    'name': org.get('displayName'),
                    'domains': [d['id'] for d in org.get('verifiedDomains', [])]
                }
    except:
        pass
    
    return None

def get_all_users(token, limit=None):
    """Get all users in the organization."""
    print("\nFetching all users in the organization...")
    
    headers = {'Authorization': f'Bearer {token}'}
    users = []
    
    url = "https://graph.microsoft.com/v1.0/users"
    params = {
        '$select': 'id,mail,userPrincipalName,displayName,proxyAddresses',
        '$filter': 'accountEnabled eq true',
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
                
                # Filter users with email
                for user in batch_users:
                    if user.get('mail') or user.get('userPrincipalName'):
                        users.append(user)
                
                # Check limit
                if limit and len(users) >= limit:
                    users = users[:limit]
                    print(f"  Limited to {limit} users as requested")
                    break
                
                # Get next page
                url = data.get('@odata.nextLink')
                page += 1
                
            else:
                print(f"  Failed to get users: {response.status_code}")
                if response.text:
                    print(f"  Error: {response.text[:200]}")
                break
                
        except Exception as e:
            print(f"  Error fetching users: {e}")
            break
    
    print(f"✓ Found {len(users)} active users")
    return users

def process_user_messages(token, user, org_domains):
    """Process messages for a single user."""
    headers = {'Authorization': f'Bearer {token}'}
    user_email = user.get('mail') or user.get('userPrincipalName')
    user_id = user.get('id')
    user_name = user.get('displayName', user_email)
    
    local_sent = defaultdict(int)
    local_received = defaultdict(int)
    message_count = 0
    
    try:
        # Get user's messages
        url = f"https://graph.microsoft.com/v1.0/users/{user_id}/messages"
        params = {
            '$select': 'sender,toRecipients,ccRecipients,receivedDateTime',
            '$top': 250,  # Get more messages per user
            '$orderby': 'receivedDateTime desc'
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=30)
        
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
                recipients = []
                recipients.extend(message.get('toRecipients', []))
                recipients.extend(message.get('ccRecipients', []))
                
                for recipient in recipients:
                    email = recipient.get('emailAddress', {}).get('address', '')
                    if '@' in email:
                        domain = email.split('@')[1].lower()
                        if domain not in org_domains:
                            local_sent[domain] += 1
            
            # Update global domains
            if local_sent or local_received:
                with domains_lock:
                    for domain, count in local_sent.items():
                        sent_domains[domain] += count
                    for domain, count in local_received.items():
                        received_domains[domain] += count
                    
                    stats['processed_users'] += 1
                    stats['total_messages'] += message_count
                    if message_count > 0:
                        stats['users_with_email'] += 1
                
                print(f"  ✓ {user_name}: {message_count} messages, {len(local_sent)} sent domains, {len(local_received)} received domains")
            
        elif response.status_code == 403:
            with domains_lock:
                stats['failed_users'] += 1
        else:
            with domains_lock:
                stats['failed_users'] += 1
                
    except Exception as e:
        with domains_lock:
            stats['failed_users'] += 1
    
    return message_count

def process_all_users(token, users, org_domains, max_workers=10):
    """Process all users in parallel."""
    print(f"\nProcessing {len(users)} users...")
    print("(Processing details shown for users with email activity)")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(process_user_messages, token, user, org_domains)
            for user in users
        ]
        
        # Process with progress indicator
        for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
            if i % 100 == 0:
                print(f"  Progress: {i}/{len(users)} users processed...")
    
    print(f"\n✓ Processing complete!")

def save_comprehensive_results(org_info):
    """Save detailed results with analysis."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Create results directory
    results_dir = f'extraction_results_{timestamp}'
    os.makedirs(results_dir, exist_ok=True)
    
    # Save sent domains with categories
    if sent_domains:
        sent_file = os.path.join(results_dir, 'sent_domains.csv')
        with open(sent_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'email_count', 'percentage', 'category'])
            
            total_sent = sum(sent_domains.values())
            for rank, (domain, count) in enumerate(sorted(sent_domains.items(), key=lambda x: x[1], reverse=True), 1):
                percentage = (count / total_sent) * 100
                category = categorize_domain(domain)
                writer.writerow([rank, domain, count, f"{percentage:.2f}%", category])
        
        print(f"✓ Sent domains saved to: {sent_file}")
    
    # Save received domains
    if received_domains:
        received_file = os.path.join(results_dir, 'received_domains.csv')
        with open(received_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'email_count', 'percentage', 'category'])
            
            total_received = sum(received_domains.values())
            for rank, (domain, count) in enumerate(sorted(received_domains.items(), key=lambda x: x[1], reverse=True), 1):
                percentage = (count / total_received) * 100
                category = categorize_domain(domain)
                writer.writerow([rank, domain, count, f"{percentage:.2f}%", category])
        
        print(f"✓ Received domains saved to: {received_file}")
    
    # Generate executive summary
    summary_file = os.path.join(results_dir, 'executive_summary.txt')
    with open(summary_file, 'w') as f:
        f.write("="*70 + "\n")
        f.write("MICROSOFT 365 EMAIL DOMAIN ANALYSIS - EXECUTIVE SUMMARY\n")
        f.write("="*70 + "\n\n")
        
        f.write(f"Organization: {org_info.get('name', 'Unknown')}\n")
        f.write(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Report Location: {results_dir}/\n\n")
        
        f.write("KEY METRICS:\n")
        f.write("-"*50 + "\n")
        f.write(f"• Total users analyzed: {stats['total_users']:,}\n")
        f.write(f"• Users with email activity: {stats['users_with_email']:,}\n")
        f.write(f"• Total messages analyzed: {stats['total_messages']:,}\n")
        f.write(f"• Unique domains (outbound): {len(sent_domains):,}\n")
        f.write(f"• Unique domains (inbound): {len(received_domains):,}\n\n")
        
        f.write("TOP 25 EXTERNAL DOMAINS (OUTBOUND COMMUNICATION):\n")
        f.write("-"*50 + "\n")
        for i, (domain, count) in enumerate(sorted(sent_domains.items(), key=lambda x: x[1], reverse=True)[:25], 1):
            f.write(f"{i:3}. {domain:40} {count:,} emails\n")
        
        f.write("\nTOP 25 EXTERNAL DOMAINS (INBOUND COMMUNICATION):\n")
        f.write("-"*50 + "\n")
        for i, (domain, count) in enumerate(sorted(received_domains.items(), key=lambda x: x[1], reverse=True)[:25], 1):
            f.write(f"{i:3}. {domain:40} {count:,} emails\n")
        
        # Category analysis
        f.write("\nDOMAIN CATEGORIES (OUTBOUND):\n")
        f.write("-"*50 + "\n")
        sent_categories = defaultdict(int)
        for domain, count in sent_domains.items():
            category = categorize_domain(domain)
            sent_categories[category] += count
        
        for category, count in sorted(sent_categories.items(), key=lambda x: x[1], reverse=True):
            f.write(f"• {category:25} {count:,} emails\n")
        
        f.write("\nRECOMMENDATIONS:\n")
        f.write("-"*50 + "\n")
        f.write("1. Review top domains for potential security risks\n")
        f.write("2. Verify all business-critical domains are legitimate\n")
        f.write("3. Consider implementing SPF/DKIM/DMARC for top domains\n")
        f.write("4. Monitor unusual or suspicious domain patterns\n")
        f.write("5. Regular audits of email communication patterns\n")
    
    print(f"✓ Executive summary saved to: {summary_file}")
    print(f"\n📁 All results saved in: {results_dir}/")
    
    return results_dir

def categorize_domain(domain):
    """Categorize domain by type."""
    domain_lower = domain.lower()
    
    # Email providers
    if any(provider in domain_lower for provider in ['gmail', 'yahoo', 'outlook', 'hotmail', 'aol', 'protonmail', 'mail.com', 'yandex']):
        return 'Public Email Provider'
    
    # Social media
    if any(social in domain_lower for social in ['facebook', 'twitter', 'linkedin', 'instagram', 'tiktok', 'snapchat']):
        return 'Social Media'
    
    # Microsoft services
    if any(ms in domain_lower for ms in ['microsoft', 'office365', 'outlook.com', 'live.com', 'msn.com', 'azure']):
        return 'Microsoft Services'
    
    # Google services
    if any(g in domain_lower for g in ['google', 'gmail', 'googlemail', 'youtube']):
        return 'Google Services'
    
    # Cloud services
    if any(cloud in domain_lower for cloud in ['amazonaws', 'aws', 'cloudflare', 'digitalocean']):
        return 'Cloud Infrastructure'
    
    # Education
    if domain_lower.endswith('.edu'):
        return 'Education'
    
    # Government
    if domain_lower.endswith('.gov'):
        return 'Government'
    
    # Non-profit
    if domain_lower.endswith('.org'):
        return 'Organization/Non-Profit'
    
    return 'Business/Corporate'

def main():
    print("="*70)
    print("MICROSOFT 365 ORGANIZATION-WIDE DOMAIN EXTRACTOR")
    print("Using App Registration with Application Permissions")
    print("="*70)
    
    # Load configuration
    config = load_app_config()
    
    # Get app token
    token = get_app_token(config)
    if not token:
        print("\n❌ Failed to authenticate.")
        print("\nPlease ensure:")
        print("1. App registration is complete")
        print("2. Client secret is valid")
        print("3. API permissions are granted with admin consent:")
        print("   - User.Read.All")
        print("   - Mail.Read or Mail.ReadBasic.All")
        return
    
    # Get organization info
    org_info = get_organization_info(token)
    if org_info:
        print(f"\n✓ Organization: {org_info['name']}")
        print(f"✓ Verified domains: {', '.join(org_info['domains'])}")
        org_domains = set(org_info['domains'])
    else:
        org_domains = set()
    
    # Ask for processing limit
    print("\nHow many users to process?")
    print("1. First 100 users (testing)")
    print("2. First 500 users")
    print("3. First 1000 users")
    print("4. All users (may take hours)")
    
    choice = input("\nSelect option (1-4): ").strip() or "1"
    
    limits = {
        '1': 100,
        '2': 500,
        '3': 1000,
        '4': None
    }
    
    user_limit = limits.get(choice, 100)
    
    # Get users
    users = get_all_users(token, limit=user_limit)
    if not users:
        print("\n❌ No users found.")
        return
    
    stats['total_users'] = len(users)
    
    # Process users
    max_workers = min(20, max(1, len(users) // 50))  # Dynamic worker count
    process_all_users(token, users, org_domains, max_workers)
    
    # Display results
    print("\n" + "="*70)
    print("EXTRACTION RESULTS")
    print("="*70)
    
    print(f"\nProcessing Statistics:")
    print(f"  • Total users: {stats['total_users']:,}")
    print(f"  • Successfully processed: {stats['processed_users']:,}")
    print(f"  • Users with emails: {stats['users_with_email']:,}")
    print(f"  • Failed/No access: {stats['failed_users']:,}")
    print(f"  • Total messages analyzed: {stats['total_messages']:,}")
    
    if sent_domains:
        print(f"\n📤 TOP 10 DOMAINS YOUR ORGANIZATION SENDS TO:")
        print("-"*50)
        for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {domain:35} {count:,} emails")
    
    if received_domains:
        print(f"\n📥 TOP 10 DOMAINS SENDING TO YOUR ORGANIZATION:")
        print("-"*50)
        for domain, count in sorted(received_domains.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {domain:35} {count:,} emails")
    
    print(f"\n📊 Summary:")
    print(f"  • Unique outbound domains: {len(sent_domains):,}")
    print(f"  • Unique inbound domains: {len(received_domains):,}")
    
    # Save results
    if sent_domains or received_domains:
        results_dir = save_comprehensive_results(org_info or {})
        print(f"\n✅ Extraction complete!")
        print(f"📁 Results saved in: {results_dir}/")
    else:
        print("\n⚠️ No email domains found.")
        print("This might indicate insufficient permissions or no email activity.")

if __name__ == '__main__':
    main()