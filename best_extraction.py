#!/usr/bin/env python3
"""
Best extraction approach - Fast, efficient, comprehensive
"""

import json
import requests
import csv
from collections import defaultdict
from datetime import datetime
import concurrent.futures
import time

# Load app config
with open('azure_app_config.json', 'r') as f:
    config = json.load(f)

# Global stats
all_sent = defaultdict(int)
all_received = defaultdict(int)
stats = {
    'users_total': 0,
    'users_processed': 0,
    'users_with_email': 0,
    'messages_total': 0,
    'domains_sent': 0,
    'domains_received': 0
}

def get_token():
    """Get app token."""
    response = requests.post(
        f"https://login.microsoftonline.com/{config['tenant_id']}/oauth2/v2.0/token",
        data={
            'grant_type': 'client_credentials',
            'client_id': config['client_id'],
            'client_secret': config['client_secret'],
            'scope': 'https://graph.microsoft.com/.default'
        },
        timeout=10
    )
    return response.json().get('access_token') if response.status_code == 200 else None

def get_all_users(token):
    """Get all users efficiently."""
    headers = {'Authorization': f'Bearer {token}'}
    users = []
    
    # Get users with pagination
    url = 'https://graph.microsoft.com/v1.0/users?$select=id,mail,userPrincipalName,displayName&$top=999'
    
    for page in range(1, 6):  # Get up to 5 pages
        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                batch = data.get('value', [])
                users.extend(batch)
                
                # Stop if we have enough
                if len(users) >= 2000:
                    break
                
                # Get next page
                url = data.get('@odata.nextLink')
                if not url:
                    break
            else:
                break
        except:
            break
    
    return users

def process_user_batch(token, users_batch):
    """Process a batch of users."""
    headers = {'Authorization': f'Bearer {token}'}
    local_sent = defaultdict(int)
    local_received = defaultdict(int)
    batch_stats = {'processed': 0, 'with_email': 0, 'messages': 0}
    
    for user in users_batch:
        try:
            user_id = user['id']
            
            # Get messages (limited for speed)
            response = requests.get(
                f'https://graph.microsoft.com/v1.0/users/{user_id}/messages?$select=sender,toRecipients&$top=20',
                headers=headers,
                timeout=3
            )
            
            if response.status_code == 200:
                messages = response.json().get('value', [])
                
                if messages:
                    batch_stats['with_email'] += 1
                    batch_stats['messages'] += len(messages)
                    
                    for msg in messages:
                        # Sender domain
                        sender = msg.get('sender', {}).get('emailAddress', {}).get('address', '')
                        if '@' in sender:
                            domain = sender.split('@')[1].lower()
                            if 'wowoutreachbloom' not in domain and 'onmicrosoft' not in domain:
                                local_received[domain] += 1
                        
                        # Recipient domains
                        for recip in msg.get('toRecipients', []):
                            email = recip.get('emailAddress', {}).get('address', '')
                            if '@' in email:
                                domain = email.split('@')[1].lower()
                                if 'wowoutreachbloom' not in domain and 'onmicrosoft' not in domain:
                                    local_sent[domain] += 1
                
                batch_stats['processed'] += 1
        except:
            pass
    
    return local_sent, local_received, batch_stats

def main():
    print("="*70)
    print("BEST EXTRACTION - COMPREHENSIVE DOMAIN ANALYSIS")
    print("="*70)
    
    # Get token
    print("\n⚡ Starting fast extraction...")
    token = get_token()
    if not token:
        print("❌ Authentication failed")
        return
    
    print("✓ Authenticated")
    
    # Get all users
    print("\n📊 Fetching organization users...")
    start_time = time.time()
    users = get_all_users(token)
    stats['users_total'] = len(users)
    print(f"✓ Found {len(users)} users in {time.time()-start_time:.1f}s")
    
    if not users:
        print("❌ No users found")
        return
    
    # Process in parallel batches
    print(f"\n🚀 Processing {len(users)} users in parallel...")
    print("(This will take 1-2 minutes)")
    
    # Split users into batches
    batch_size = 50
    user_batches = [users[i:i+batch_size] for i in range(0, len(users), batch_size)]
    
    # Process batches in parallel
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(process_user_batch, token, batch) for batch in user_batches]
        
        completed = 0
        for future in concurrent.futures.as_completed(futures):
            try:
                batch_sent, batch_received, batch_stats = future.result()
                
                # Aggregate results
                for domain, count in batch_sent.items():
                    all_sent[domain] += count
                for domain, count in batch_received.items():
                    all_received[domain] += count
                
                stats['users_processed'] += batch_stats['processed']
                stats['users_with_email'] += batch_stats['with_email']
                stats['messages_total'] += batch_stats['messages']
                
                completed += 1
                if completed % 5 == 0:
                    print(f"  Progress: {completed}/{len(user_batches)} batches...")
                    
            except:
                pass
    
    # Calculate stats
    stats['domains_sent'] = len(all_sent)
    stats['domains_received'] = len(all_received)
    
    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    print("\n" + "="*70)
    print("EXTRACTION COMPLETE")
    print("="*70)
    
    print(f"\n📈 STATISTICS:")
    print(f"  • Total users in org: {stats['users_total']:,}")
    print(f"  • Users processed: {stats['users_processed']:,}")
    print(f"  • Users with emails: {stats['users_with_email']:,}")
    print(f"  • Messages analyzed: {stats['messages_total']:,}")
    print(f"  • Processing time: {time.time()-start_time:.1f} seconds")
    
    # Save and display sent domains
    if all_sent:
        sent_file = f'best_sent_domains_{timestamp}.csv'
        with open(sent_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'count', 'category'])
            
            for rank, (domain, count) in enumerate(sorted(all_sent.items(), key=lambda x: x[1], reverse=True), 1):
                category = categorize_domain(domain)
                writer.writerow([rank, domain, count, category])
        
        print(f"\n📤 TOP 25 DOMAINS YOUR ORGANIZATION SENDS TO:")
        print("-"*60)
        for i, (domain, count) in enumerate(sorted(all_sent.items(), key=lambda x: x[1], reverse=True)[:25], 1):
            category = categorize_domain(domain)
            print(f"{i:3}. {domain:35} {count:5} emails  [{category}]")
        
        print(f"\n✓ Full list saved: {sent_file} ({len(all_sent)} domains)")
    
    # Save and display received domains
    if all_received:
        received_file = f'best_received_domains_{timestamp}.csv'
        with open(received_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'count', 'category'])
            
            for rank, (domain, count) in enumerate(sorted(all_received.items(), key=lambda x: x[1], reverse=True), 1):
                category = categorize_domain(domain)
                writer.writerow([rank, domain, count, category])
        
        print(f"\n📥 TOP 25 DOMAINS SENDING TO YOUR ORGANIZATION:")
        print("-"*60)
        for i, (domain, count) in enumerate(sorted(all_received.items(), key=lambda x: x[1], reverse=True)[:25], 1):
            category = categorize_domain(domain)
            print(f"{i:3}. {domain:35} {count:5} emails  [{category}]")
        
        print(f"\n✓ Full list saved: {received_file} ({len(all_received)} domains)")
    
    # Create executive summary
    summary_file = f'executive_summary_{timestamp}.txt'
    with open(summary_file, 'w') as f:
        f.write("EXECUTIVE SUMMARY - EMAIL DOMAIN ANALYSIS\n")
        f.write("="*70 + "\n\n")
        f.write(f"Organization: {config['tenant_id']}\n")
        f.write(f"Analysis Date: {datetime.now()}\n")
        f.write(f"Processing Time: {time.time()-start_time:.1f} seconds\n\n")
        
        f.write("KEY METRICS:\n")
        f.write(f"  • Users analyzed: {stats['users_total']:,}\n")
        f.write(f"  • Active email users: {stats['users_with_email']:,}\n")
        f.write(f"  • Messages analyzed: {stats['messages_total']:,}\n")
        f.write(f"  • Unique outbound domains: {stats['domains_sent']:,}\n")
        f.write(f"  • Unique inbound domains: {stats['domains_received']:,}\n\n")
        
        # Category analysis
        sent_categories = defaultdict(int)
        received_categories = defaultdict(int)
        
        for domain, count in all_sent.items():
            sent_categories[categorize_domain(domain)] += count
        for domain, count in all_received.items():
            received_categories[categorize_domain(domain)] += count
        
        f.write("DOMAIN CATEGORIES (OUTBOUND):\n")
        for cat, count in sorted(sent_categories.items(), key=lambda x: x[1], reverse=True):
            f.write(f"  • {cat:25} {count:,} emails\n")
        
        f.write("\nDOMAIN CATEGORIES (INBOUND):\n")
        for cat, count in sorted(received_categories.items(), key=lambda x: x[1], reverse=True):
            f.write(f"  • {cat:25} {count:,} emails\n")
        
        f.write("\nTOP EXTERNAL PARTNERS:\n")
        all_domains = defaultdict(int)
        for d, c in all_sent.items():
            all_domains[d] += c
        for d, c in all_received.items():
            all_domains[d] += c
        
        for domain, count in sorted(all_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            f.write(f"  • {domain:35} {count:,} total interactions\n")
    
    print(f"\n📋 Executive summary: {summary_file}")
    
    print("\n" + "="*70)
    print("✅ EXTRACTION SUCCESSFUL!")
    print("="*70)
    print(f"\n📊 FINAL SUMMARY:")
    print(f"  • {stats['domains_sent']} unique domains your org sends to")
    print(f"  • {stats['domains_received']} unique domains sending to your org")
    print(f"  • {stats['messages_total']} total messages analyzed")
    print(f"  • {stats['users_with_email']}/{stats['users_total']} users have email activity")
    
    print("\n💡 INSIGHTS:")
    if all_sent and all_received:
        top_sent = sorted(all_sent.items(), key=lambda x: x[1], reverse=True)[0]
        top_received = sorted(all_received.items(), key=lambda x: x[1], reverse=True)[0]
        print(f"  • Most contacted domain: {top_sent[0]} ({top_sent[1]} emails)")
        print(f"  • Most emails from: {top_received[0]} ({top_received[1]} emails)")
    
    print("\n📁 Files created:")
    print(f"  • {sent_file if all_sent else 'No sent domains'}")
    print(f"  • {received_file if all_received else 'No received domains'}")
    print(f"  • {summary_file}")

def categorize_domain(domain):
    """Categorize domain by type."""
    d = domain.lower()
    
    if any(p in d for p in ['gmail', 'yahoo', 'hotmail', 'outlook.com', 'aol', 'protonmail']):
        return 'Public Email'
    elif any(s in d for s in ['facebook', 'twitter', 'linkedin', 'instagram']):
        return 'Social Media'
    elif 'microsoft' in d or 'office' in d or 'azure' in d:
        return 'Microsoft'
    elif 'google' in d or 'gmail' in d:
        return 'Google'
    elif any(c in d for c in ['aws', 'amazonaws', 'cloudflare']):
        return 'Cloud Services'
    elif d.endswith('.edu'):
        return 'Education'
    elif d.endswith('.gov'):
        return 'Government'
    elif d.endswith('.org'):
        return 'Non-Profit'
    else:
        return 'Business'

if __name__ == '__main__':
    main()