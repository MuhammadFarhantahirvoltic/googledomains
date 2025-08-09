#!/usr/bin/env python3
"""
Verify we have ALL domains by running a comprehensive check
"""

import json
import requests
import csv
from collections import defaultdict
from datetime import datetime
import glob
import os

def get_token():
    """Get fresh token for verification."""
    try:
        with open('azure_app_config.json', 'r') as f:
            config = json.load(f)
        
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
        
        if response.status_code == 200:
            return response.json().get('access_token')
    except:
        pass
    return None

def verify_extraction_completeness():
    """Verify we extracted all possible domains."""
    print("="*70)
    print("VERIFICATION: CHECKING IF WE GOT ALL DOMAINS")
    print("="*70)
    
    # 1. Check existing consolidated file
    print("\n1. CHECKING EXISTING CONSOLIDATED FILE:")
    print("-"*40)
    
    existing_domains = set()
    csv_files = glob.glob('ALL_UNIQUE_DOMAINS_*.csv')
    if csv_files:
        latest_file = max(csv_files, key=os.path.getctime)
        with open(latest_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if 'Domain' in row:
                    existing_domains.add(row['Domain'].lower())
        print(f"✓ Found {len(existing_domains)} unique domains in consolidated file")
    else:
        print("✗ No consolidated file found")
    
    # 2. Check all individual source files
    print("\n2. CHECKING ALL SOURCE FILES:")
    print("-"*40)
    
    all_source_domains = set()
    
    # Check CSV files
    for pattern in ['*domain*.csv', '*sent*.csv', '*received*.csv']:
        for file in glob.glob(pattern):
            try:
                with open(file, 'r') as f:
                    reader = csv.reader(f)
                    for row in reader:
                        for cell in row:
                            if '.' in cell and '@' not in cell and len(cell) > 3:
                                # Looks like a domain
                                domain = cell.lower().strip()
                                if not domain.startswith('http') and not domain.startswith('www.'):
                                    all_source_domains.add(domain)
            except:
                pass
    
    # Check JSON files
    for file in glob.glob('*.json'):
        try:
            with open(file, 'r') as f:
                data = json.load(f)
                # Extract domains from various structures
                if isinstance(data, dict):
                    for key in data:
                        if 'domain' in key.lower():
                            if isinstance(data[key], dict):
                                all_source_domains.update(data[key].keys())
        except:
            pass
    
    print(f"✓ Found {len(all_source_domains)} total domains across all source files")
    
    # 3. Check for missing domains
    print("\n3. CHECKING FOR MISSING DOMAINS:")
    print("-"*40)
    
    missing = all_source_domains - existing_domains
    if missing:
        print(f"⚠️ Found {len(missing)} domains in source files not in consolidated file:")
        for domain in list(missing)[:10]:
            print(f"  - {domain}")
        if len(missing) > 10:
            print(f"  ... and {len(missing)-10} more")
    else:
        print("✓ No missing domains - consolidated file is complete!")
    
    # 4. Try to get fresh data from API
    print("\n4. CHECKING LIVE API FOR NEW DOMAINS:")
    print("-"*40)
    
    token = get_token()
    if token:
        headers = {'Authorization': f'Bearer {token}'}
        
        # Quick check of recent messages
        try:
            response = requests.get(
                'https://graph.microsoft.com/v1.0/users?$top=5',
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                users = response.json().get('value', [])
                
                live_domains = set()
                messages_checked = 0
                
                for user in users[:3]:  # Check first 3 users
                    try:
                        msg_response = requests.get(
                            f"https://graph.microsoft.com/v1.0/users/{user['id']}/messages?$top=10",
                            headers=headers,
                            timeout=5
                        )
                        
                        if msg_response.status_code == 200:
                            messages = msg_response.json().get('value', [])
                            messages_checked += len(messages)
                            
                            for msg in messages:
                                # Check sender
                                sender = msg.get('sender', {}).get('emailAddress', {}).get('address', '')
                                if '@' in sender:
                                    domain = sender.split('@')[1].lower()
                                    live_domains.add(domain)
                                
                                # Check recipients
                                for recip in msg.get('toRecipients', []):
                                    email = recip.get('emailAddress', {}).get('address', '')
                                    if '@' in email:
                                        domain = email.split('@')[1].lower()
                                        live_domains.add(domain)
                    except:
                        pass
                
                print(f"✓ Checked {messages_checked} recent messages from API")
                print(f"✓ Found {len(live_domains)} domains in recent activity")
                
                # Check if any are missing
                new_domains = live_domains - existing_domains
                if new_domains:
                    print(f"⚠️ Found {len(new_domains)} new domains not in consolidated file:")
                    for domain in new_domains:
                        print(f"  - {domain}")
                else:
                    print("✓ All recent domains are already in consolidated file")
                    
        except Exception as e:
            print(f"✗ Could not check live API: {e}")
    else:
        print("✗ Could not get API token for live verification")
    
    # 5. Final summary
    print("\n" + "="*70)
    print("VERIFICATION SUMMARY")
    print("="*70)
    
    total_unique = len(existing_domains | all_source_domains)
    print(f"\n📊 DOMAIN EXTRACTION COMPLETENESS:")
    print(f"  • Domains in consolidated file: {len(existing_domains)}")
    print(f"  • Domains in all source files: {len(all_source_domains)}")
    print(f"  • Total unique domains found: {total_unique}")
    
    completeness = (len(existing_domains) / total_unique * 100) if total_unique > 0 else 100
    print(f"\n📈 COMPLETENESS SCORE: {completeness:.1f}%")
    
    if completeness >= 99:
        print("✅ EXCELLENT: You have captured virtually ALL domains!")
    elif completeness >= 95:
        print("✅ VERY GOOD: You have captured most domains!")
    elif completeness >= 90:
        print("⚠️ GOOD: You have captured many domains, but some may be missing")
    else:
        print("⚠️ INCOMPLETE: Additional extraction may be needed")
    
    # Return statistics
    return {
        'consolidated_domains': len(existing_domains),
        'source_domains': len(all_source_domains),
        'total_unique': total_unique,
        'completeness': completeness,
        'missing_domains': len(missing) if missing else 0
    }

if __name__ == '__main__':
    stats = verify_extraction_completeness()
    
    # Save verification report
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    with open(f'domain_verification_{timestamp}.txt', 'w') as f:
        f.write("DOMAIN EXTRACTION VERIFICATION REPORT\n")
        f.write("="*50 + "\n")
        f.write(f"Timestamp: {datetime.now()}\n")
        f.write(f"Consolidated Domains: {stats['consolidated_domains']}\n")
        f.write(f"Source File Domains: {stats['source_domains']}\n")
        f.write(f"Total Unique Domains: {stats['total_unique']}\n")
        f.write(f"Completeness Score: {stats['completeness']:.1f}%\n")
        f.write(f"Missing Domains: {stats['missing_domains']}\n")
    
    print(f"\n📄 Verification report saved: domain_verification_{timestamp}.txt")