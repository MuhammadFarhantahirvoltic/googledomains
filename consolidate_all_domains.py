#!/usr/bin/env python3
"""
Complete Domain Consolidation Script
Merges ALL unique domains from every source into a single comprehensive file
"""

import os
import csv
import json
import glob
from collections import defaultdict
from datetime import datetime
import re

class DomainConsolidator:
    def __init__(self):
        self.all_domains = defaultdict(lambda: {
            'total_count': 0,
            'sent_count': 0,
            'received_count': 0,
            'first_seen': None,
            'last_seen': None,
            'sources': set(),
            'category': 'Unknown',
            'email_addresses': set()
        })
        self.stats = {
            'files_processed': 0,
            'csv_files': 0,
            'json_files': 0,
            'txt_files': 0,
            'total_entries': 0,
            'unique_domains': 0
        }
        
    def categorize_domain(self, domain):
        """Categorize domain by type."""
        d = domain.lower()
        
        # Email providers
        if any(p in d for p in ['gmail', 'yahoo', 'hotmail', 'outlook.com', 'aol', 'protonmail', 'icloud', 'mail.com']):
            return 'Public Email Provider'
        
        # Microsoft services
        if any(m in d for m in ['microsoft', 'office365', 'onmicrosoft', 'outlook.com', 'live.com', 'msn', 'azure', 'sharepoint', 'teams']):
            return 'Microsoft Services'
        
        # Google services
        if any(g in d for g in ['google', 'gmail', 'googlemail', 'youtube', 'googleapis']):
            return 'Google Services'
        
        # Social media
        if any(s in d for s in ['facebook', 'twitter', 'linkedin', 'instagram', 'tiktok', 'snapchat', 'pinterest', 'reddit']):
            return 'Social Media'
        
        # Cloud services
        if any(c in d for c in ['amazonaws', 'aws', 'cloudflare', 'digitalocean', 'heroku', 'netlify', 'vercel']):
            return 'Cloud Infrastructure'
        
        # Marketing/Outreach
        if any(m in d for m in ['mailchimp', 'sendgrid', 'mailgun', 'constantcontact', 'hubspot', 'salesforce', 'marketo', 'outreach', 'bloom', 'recruit', 'delightlabs', 'dlvry', 'seeders']):
            return 'Marketing/Outreach'
        
        # Development/Tech
        if any(t in d for t in ['github', 'gitlab', 'bitbucket', 'stackoverflow', 'npm', 'pypi']):
            return 'Development/Tech'
        
        # Security
        if any(s in d for s in ['virustotal', 'shodan', 'securitytrails', 'cloudflare', 'firewall']):
            return 'Security Services'
        
        # Education
        if d.endswith('.edu') or any(e in d for e in ['university', 'college', 'school', 'academy']):
            return 'Education'
        
        # Government
        if d.endswith('.gov') or d.endswith('.mil'):
            return 'Government'
        
        # Non-profit
        if d.endswith('.org'):
            return 'Organization/Non-Profit'
        
        # Country-specific
        if re.search(r'\.(co\.|ac\.|gov\.|edu\.|net\.)[a-z]{2}$', d):
            return 'Country-Specific'
        
        # Financial
        if any(f in d for f in ['bank', 'paypal', 'stripe', 'square', 'venmo', 'crypto', 'finance', 'invest']):
            return 'Financial Services'
        
        # Healthcare
        if any(h in d for h in ['health', 'medical', 'clinic', 'hospital', 'pharma']):
            return 'Healthcare'
        
        return 'Business/Corporate'
    
    def process_csv_file(self, filepath):
        """Process CSV files containing domain data."""
        print(f"  Processing CSV: {os.path.basename(filepath)}")
        
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames:
                    return
                
                # Determine file type (sent/received)
                is_sent = 'sent' in filepath.lower()
                is_received = 'received' in filepath.lower()
                
                for row in reader:
                    # Try different column names
                    domain = None
                    count = 0
                    
                    # Common domain column names
                    for col in ['domain', 'Domain', 'DOMAIN', 'email_domain', 'recipient_domain', 'sender_domain']:
                        if col in row:
                            domain = row[col]
                            break
                    
                    # Common count column names
                    for col in ['count', 'Count', 'COUNT', 'email_count', 'total_count', 'frequency']:
                        if col in row:
                            try:
                                count = int(row[col])
                            except:
                                count = 1
                            break
                    
                    if domain and domain.strip():
                        domain = domain.strip().lower()
                        
                        # Skip invalid domains
                        if '@' in domain or ' ' in domain or len(domain) < 3:
                            continue
                        
                        # Update domain data
                        self.all_domains[domain]['total_count'] += count
                        
                        if is_sent:
                            self.all_domains[domain]['sent_count'] += count
                        elif is_received:
                            self.all_domains[domain]['received_count'] += count
                        
                        self.all_domains[domain]['sources'].add(os.path.basename(filepath))
                        self.all_domains[domain]['category'] = self.categorize_domain(domain)
                        
                        # Update timestamps
                        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        if not self.all_domains[domain]['first_seen']:
                            self.all_domains[domain]['first_seen'] = current_time
                        self.all_domains[domain]['last_seen'] = current_time
                        
                        self.stats['total_entries'] += 1
                
                self.stats['csv_files'] += 1
                
        except Exception as e:
            print(f"    Error processing {filepath}: {e}")
    
    def process_json_file(self, filepath):
        """Process JSON files containing domain data."""
        print(f"  Processing JSON: {os.path.basename(filepath)}")
        
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                data = json.load(f)
                
                # Handle different JSON structures
                if isinstance(data, dict):
                    # Check for domain lists
                    for key in ['domains', 'sent_domains', 'received_domains', 'all_domains', 'domain_summary']:
                        if key in data:
                            domain_data = data[key]
                            is_sent = 'sent' in key
                            is_received = 'received' in key
                            
                            if isinstance(domain_data, dict):
                                for domain, info in domain_data.items():
                                    if isinstance(info, dict):
                                        count = info.get('count', info.get('total_count', 1))
                                    else:
                                        count = int(info) if isinstance(info, (int, str)) else 1
                                    
                                    domain = domain.strip().lower()
                                    self.all_domains[domain]['total_count'] += count
                                    
                                    if is_sent:
                                        self.all_domains[domain]['sent_count'] += count
                                    elif is_received:
                                        self.all_domains[domain]['received_count'] += count
                                    
                                    self.all_domains[domain]['sources'].add(os.path.basename(filepath))
                                    self.all_domains[domain]['category'] = self.categorize_domain(domain)
                                    self.stats['total_entries'] += 1
                    
                    # Check for user data with emails
                    if 'value' in data or 'users' in data or 'user_mailbox_data' in data:
                        user_data = data.get('value', data.get('users', data.get('user_mailbox_data', [])))
                        if isinstance(user_data, list):
                            for user in user_data:
                                # Extract email domains from user data
                                for field in ['mail', 'email', 'userPrincipalName', 'emailAddress']:
                                    if field in user and user[field]:
                                        email = user[field]
                                        if '@' in email:
                                            domain = email.split('@')[1].lower()
                                            self.all_domains[domain]['total_count'] += 1
                                            self.all_domains[domain]['sources'].add(os.path.basename(filepath))
                                            self.all_domains[domain]['category'] = self.categorize_domain(domain)
                                            self.all_domains[domain]['email_addresses'].add(email)
                                            self.stats['total_entries'] += 1
                
                elif isinstance(data, list):
                    # Handle list of domains or users
                    for item in data:
                        if isinstance(item, str) and '.' in item and '@' not in item:
                            # It's a domain
                            domain = item.strip().lower()
                            self.all_domains[domain]['total_count'] += 1
                            self.all_domains[domain]['sources'].add(os.path.basename(filepath))
                            self.all_domains[domain]['category'] = self.categorize_domain(domain)
                            self.stats['total_entries'] += 1
                        elif isinstance(item, dict):
                            # Extract domain from dict
                            domain = item.get('domain', item.get('name', ''))
                            if domain:
                                domain = domain.strip().lower()
                                count = item.get('count', item.get('total_count', 1))
                                self.all_domains[domain]['total_count'] += count
                                self.all_domains[domain]['sources'].add(os.path.basename(filepath))
                                self.all_domains[domain]['category'] = self.categorize_domain(domain)
                                self.stats['total_entries'] += 1
                
                self.stats['json_files'] += 1
                
        except Exception as e:
            print(f"    Error processing {filepath}: {e}")
    
    def process_txt_file(self, filepath):
        """Process text files that might contain domains."""
        print(f"  Processing TXT: {os.path.basename(filepath)}")
        
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                
                # Find all potential domains using regex
                domain_pattern = r'\b([a-zA-Z0-9][a-zA-Z0-9-]{0,61}[a-zA-Z0-9]\.)+[a-zA-Z]{2,}\b'
                domains = re.findall(domain_pattern, content)
                
                for domain_match in domains:
                    domain = ''.join(domain_match).lower()
                    
                    # Filter out common false positives
                    if domain.startswith('www.'):
                        domain = domain[4:]
                    
                    # Skip if too short or contains certain patterns
                    if len(domain) < 4 or domain.count('.') > 5:
                        continue
                    
                    self.all_domains[domain]['total_count'] += 1
                    self.all_domains[domain]['sources'].add(os.path.basename(filepath))
                    self.all_domains[domain]['category'] = self.categorize_domain(domain)
                    self.stats['total_entries'] += 1
                
                self.stats['txt_files'] += 1
                
        except Exception as e:
            print(f"    Error processing {filepath}: {e}")
    
    def consolidate_all_files(self):
        """Find and process all domain-related files."""
        print("\n" + "="*70)
        print("SCANNING FOR ALL DOMAIN FILES")
        print("="*70)
        
        # Define patterns to search for
        patterns = [
            '*domain*.csv',
            '*domain*.json',
            '*domain*.txt',
            'users_database.json',
            'mailbox_data.json',
            'domain_analysis.json',
            'executive_summary*.txt',
            'extraction_report*.txt',
            'agent*report*.txt',
            'consolidated_*.csv'
        ]
        
        all_files = set()
        
        # Find all matching files
        for pattern in patterns:
            matching_files = glob.glob(pattern)
            all_files.update(matching_files)
        
        print(f"\nFound {len(all_files)} files to process")
        
        # Process each file
        for filepath in sorted(all_files):
            self.stats['files_processed'] += 1
            
            if filepath.endswith('.csv'):
                self.process_csv_file(filepath)
            elif filepath.endswith('.json'):
                self.process_json_file(filepath)
            elif filepath.endswith('.txt'):
                self.process_txt_file(filepath)
        
        self.stats['unique_domains'] = len(self.all_domains)
    
    def save_consolidated_file(self):
        """Save all unique domains to a single comprehensive file."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save as CSV
        csv_filename = f'ALL_UNIQUE_DOMAINS_{timestamp}.csv'
        with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'Rank', 'Domain', 'Category', 'Total_Count', 
                'Sent_Count', 'Received_Count', 'Direction',
                'First_Seen', 'Last_Seen', 'Sources', 'Risk_Level'
            ])
            
            # Sort domains by total count
            sorted_domains = sorted(self.all_domains.items(), 
                                  key=lambda x: x[1]['total_count'], 
                                  reverse=True)
            
            # Write domain data
            for rank, (domain, data) in enumerate(sorted_domains, 1):
                # Determine primary direction
                if data['sent_count'] > data['received_count']:
                    direction = 'Outbound'
                elif data['received_count'] > data['sent_count']:
                    direction = 'Inbound'
                else:
                    direction = 'Bidirectional'
                
                # Assess risk level
                risk_level = self.assess_risk(domain, data)
                
                writer.writerow([
                    rank,
                    domain,
                    data['category'],
                    data['total_count'],
                    data['sent_count'],
                    data['received_count'],
                    direction,
                    data['first_seen'] or 'Unknown',
                    data['last_seen'] or 'Unknown',
                    '; '.join(sorted(data['sources'])) if data['sources'] else 'Unknown',
                    risk_level
                ])
        
        # Save as JSON for programmatic access
        json_filename = f'ALL_UNIQUE_DOMAINS_{timestamp}.json'
        with open(json_filename, 'w', encoding='utf-8') as f:
            json_data = {
                'metadata': {
                    'timestamp': timestamp,
                    'total_unique_domains': self.stats['unique_domains'],
                    'total_entries_processed': self.stats['total_entries'],
                    'files_processed': self.stats['files_processed'],
                    'statistics': self.stats
                },
                'domains': {}
            }
            
            for domain, data in sorted_domains:
                json_data['domains'][domain] = {
                    'category': data['category'],
                    'total_count': data['total_count'],
                    'sent_count': data['sent_count'],
                    'received_count': data['received_count'],
                    'first_seen': data['first_seen'],
                    'last_seen': data['last_seen'],
                    'sources': list(data['sources']),
                    'email_addresses': list(data['email_addresses']) if data['email_addresses'] else [],
                    'risk_level': self.assess_risk(domain, data)
                }
            
            json.dump(json_data, f, indent=2)
        
        # Save summary report
        report_filename = f'DOMAIN_CONSOLIDATION_REPORT_{timestamp}.txt'
        with open(report_filename, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("COMPLETE DOMAIN CONSOLIDATION REPORT\n")
            f.write("="*70 + "\n\n")
            
            f.write(f"Report Generated: {datetime.now()}\n")
            f.write(f"Organization: wowoutreachbloom.com\n\n")
            
            f.write("PROCESSING STATISTICS:\n")
            f.write("-"*40 + "\n")
            f.write(f"Files Processed: {self.stats['files_processed']}\n")
            f.write(f"  CSV Files: {self.stats['csv_files']}\n")
            f.write(f"  JSON Files: {self.stats['json_files']}\n")
            f.write(f"  TXT Files: {self.stats['txt_files']}\n")
            f.write(f"Total Entries Processed: {self.stats['total_entries']:,}\n")
            f.write(f"Unique Domains Found: {self.stats['unique_domains']:,}\n\n")
            
            # Category breakdown
            f.write("DOMAINS BY CATEGORY:\n")
            f.write("-"*40 + "\n")
            category_counts = defaultdict(int)
            for domain, data in self.all_domains.items():
                category_counts[data['category']] += 1
            
            for category, count in sorted(category_counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / self.stats['unique_domains']) * 100
                f.write(f"{category:30} {count:6} ({percentage:.1f}%)\n")
            
            f.write("\nTOP 50 DOMAINS BY TOTAL ACTIVITY:\n")
            f.write("-"*40 + "\n")
            for rank, (domain, data) in enumerate(sorted_domains[:50], 1):
                f.write(f"{rank:3}. {domain:40} {data['total_count']:8} [{data['category']}]\n")
            
            f.write("\nTOP 20 OUTBOUND DOMAINS (SENT TO):\n")
            f.write("-"*40 + "\n")
            sent_domains = [(d, data) for d, data in self.all_domains.items() if data['sent_count'] > 0]
            sent_domains.sort(key=lambda x: x[1]['sent_count'], reverse=True)
            for rank, (domain, data) in enumerate(sent_domains[:20], 1):
                f.write(f"{rank:3}. {domain:40} {data['sent_count']:8}\n")
            
            f.write("\nTOP 20 INBOUND DOMAINS (RECEIVED FROM):\n")
            f.write("-"*40 + "\n")
            received_domains = [(d, data) for d, data in self.all_domains.items() if data['received_count'] > 0]
            received_domains.sort(key=lambda x: x[1]['received_count'], reverse=True)
            for rank, (domain, data) in enumerate(received_domains[:20], 1):
                f.write(f"{rank:3}. {domain:40} {data['received_count']:8}\n")
            
            f.write("\n" + "="*70 + "\n")
            f.write("FILES GENERATED:\n")
            f.write(f"  1. {csv_filename} - Complete CSV with all domains\n")
            f.write(f"  2. {json_filename} - JSON format for programmatic access\n")
            f.write(f"  3. {report_filename} - This summary report\n")
            f.write("="*70 + "\n")
        
        return csv_filename, json_filename, report_filename
    
    def assess_risk(self, domain, data):
        """Assess risk level of a domain."""
        # High risk indicators
        if data['category'] in ['Unknown', 'Suspicious']:
            return 'High'
        
        # Check for suspicious patterns
        suspicious_patterns = ['temp', 'test', 'click', 'track', 'redir', 'short']
        for pattern in suspicious_patterns:
            if pattern in domain.lower():
                return 'Medium'
        
        # Trusted categories
        if data['category'] in ['Microsoft Services', 'Google Services', 'Government', 'Education']:
            return 'Low'
        
        # Default
        return 'Normal'

def main():
    print("="*70)
    print("COMPLETE DOMAIN CONSOLIDATION SYSTEM")
    print("="*70)
    print("\nConsolidating ALL unique domains from every source...")
    
    # Create consolidator
    consolidator = DomainConsolidator()
    
    # Process all files
    consolidator.consolidate_all_files()
    
    # Save consolidated file
    csv_file, json_file, report_file = consolidator.save_consolidated_file()
    
    # Display results
    print("\n" + "="*70)
    print("CONSOLIDATION COMPLETE")
    print("="*70)
    
    print(f"\n📊 FINAL STATISTICS:")
    print(f"  • Files Processed: {consolidator.stats['files_processed']}")
    print(f"  • Total Entries: {consolidator.stats['total_entries']:,}")
    print(f"  • Unique Domains: {consolidator.stats['unique_domains']:,}")
    
    print(f"\n📁 FILES CREATED:")
    print(f"  ✅ {csv_file} - Main consolidated file with all domains")
    print(f"  ✅ {json_file} - JSON format for analysis")
    print(f"  ✅ {report_file} - Detailed summary report")
    
    print(f"\n✨ Successfully consolidated {consolidator.stats['unique_domains']:,} unique domains!")
    print("\nAll domains are now stored in a single comprehensive file with complete metadata.")

if __name__ == '__main__':
    main()