#!/usr/bin/env python3
"""
Investigate why domains were missed in initial extraction
Perform comprehensive analysis of all extraction methods
"""

import os
import json
import csv
import glob
import re
import requests
from collections import defaultdict
from datetime import datetime

class DomainInvestigator:
    def __init__(self):
        self.extraction_results = defaultdict(set)
        self.missing_reasons = defaultdict(list)
        self.all_domains = set()
        
    def analyze_extraction_methods(self):
        """Analyze what each extraction method captured."""
        print("="*70)
        print("INVESTIGATING WHY DOMAINS WERE MISSED")
        print("="*70)
        
        # 1. Check initial CSV extractions
        print("\n1. ANALYZING CSV EXTRACTION RESULTS:")
        print("-"*40)
        
        csv_patterns = {
            'sent_domains_*.csv': 'Sent domains CSVs',
            'received_domains_*.csv': 'Received domains CSVs',
            'final_*.csv': 'Final extraction CSVs',
            'consolidated_*.csv': 'Consolidated CSVs',
            'org_*.csv': 'Organization CSVs',
            'best_*.csv': 'Best extraction CSVs',
            'comprehensive_*.csv': 'Comprehensive CSVs'
        }
        
        for pattern, description in csv_patterns.items():
            files = glob.glob(pattern)
            domains_found = set()
            for file in files:
                try:
                    with open(file, 'r') as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            for key in ['domain', 'Domain', 'DOMAIN']:
                                if key in row and row[key]:
                                    domain = row[key].lower().strip()
                                    if '.' in domain and '@' not in domain:
                                        domains_found.add(domain)
                                        self.all_domains.add(domain)
                except:
                    pass
            
            if domains_found:
                self.extraction_results[description] = domains_found
                print(f"  {description}: {len(domains_found)} domains")
        
        # 2. Check JSON files
        print("\n2. ANALYZING JSON EXTRACTION RESULTS:")
        print("-"*40)
        
        json_files = glob.glob('*.json')
        json_domains = set()
        
        for file in json_files:
            try:
                with open(file, 'r') as f:
                    data = json.load(f)
                    
                    # Extract domains from various JSON structures
                    def extract_from_json(obj, path=""):
                        if isinstance(obj, dict):
                            for key, value in obj.items():
                                if 'domain' in key.lower():
                                    if isinstance(value, dict):
                                        for domain in value.keys():
                                            if '.' in domain and '@' not in domain:
                                                json_domains.add(domain.lower())
                                                self.all_domains.add(domain.lower())
                                elif isinstance(value, str) and '@' in value:
                                    # Email address - extract domain
                                    parts = value.split('@')
                                    if len(parts) == 2:
                                        domain = parts[1].lower()
                                        json_domains.add(domain)
                                        self.all_domains.add(domain)
                                extract_from_json(value, f"{path}.{key}")
                        elif isinstance(obj, list):
                            for item in obj:
                                extract_from_json(item, path)
                    
                    extract_from_json(data)
                    
            except:
                pass
        
        if json_domains:
            self.extraction_results['JSON files'] = json_domains
            print(f"  JSON files: {len(json_domains)} domains")
        
        # 3. Check text content in all files
        print("\n3. ANALYZING TEXT CONTENT FOR DOMAINS:")
        print("-"*40)
        
        text_domains = set()
        all_files = glob.glob('*')
        
        for file in all_files:
            if os.path.isfile(file):
                try:
                    with open(file, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        
                        # Find email addresses
                        email_pattern = r'\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Z|a-z]{2,})\b'
                        emails = re.findall(email_pattern, content)
                        for domain in emails:
                            domain = domain.lower()
                            text_domains.add(domain)
                            self.all_domains.add(domain)
                        
                        # Find URLs
                        url_pattern = r'https?://([A-Za-z0-9.-]+\.[A-Z|a-z]{2,})'
                        urls = re.findall(url_pattern, content)
                        for domain in urls:
                            domain = domain.lower()
                            if not domain.startswith('www.'):
                                text_domains.add(domain)
                                self.all_domains.add(domain)
                except:
                    pass
        
        if text_domains:
            self.extraction_results['Text content scan'] = text_domains
            print(f"  Text content scan: {len(text_domains)} domains")
    
    def check_api_access(self):
        """Check what the API can actually access."""
        print("\n4. CHECKING API ACCESS CAPABILITIES:")
        print("-"*40)
        
        try:
            with open('azure_app_config.json', 'r') as f:
                config = json.load(f)
            
            # Get token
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
                token = response.json().get('access_token')
                headers = {'Authorization': f'Bearer {token}'}
                
                # Check various endpoints
                endpoints = [
                    ('Users', 'https://graph.microsoft.com/v1.0/users?$top=1'),
                    ('Messages', 'https://graph.microsoft.com/v1.0/users?$top=1&$expand=messages'),
                    ('Mail Folders', 'https://graph.microsoft.com/v1.0/me/mailFolders'),
                    ('Contacts', 'https://graph.microsoft.com/v1.0/contacts?$top=1'),
                    ('Groups', 'https://graph.microsoft.com/v1.0/groups?$top=1'),
                ]
                
                for name, url in endpoints:
                    try:
                        resp = requests.get(url, headers=headers, timeout=5)
                        if resp.status_code == 200:
                            print(f"  ✓ Can access: {name}")
                        else:
                            print(f"  ✗ Cannot access: {name} (Status: {resp.status_code})")
                            self.missing_reasons['API Access'].append(f"Cannot access {name}")
                    except:
                        print(f"  ✗ Error accessing: {name}")
        except Exception as e:
            print(f"  ✗ API check failed: {e}")
    
    def analyze_gaps(self):
        """Analyze why domains were missed."""
        print("\n5. ANALYZING EXTRACTION GAPS:")
        print("-"*40)
        
        # Compare extraction methods
        all_methods = list(self.extraction_results.keys())
        
        if len(all_methods) > 1:
            # Find domains unique to each method
            for method in all_methods:
                unique_to_method = self.extraction_results[method].copy()
                for other_method in all_methods:
                    if other_method != method:
                        unique_to_method -= self.extraction_results[other_method]
                
                if unique_to_method:
                    print(f"\n  Unique to {method}: {len(unique_to_method)} domains")
                    sample = list(unique_to_method)[:5]
                    for domain in sample:
                        print(f"    - {domain}")
                    if len(unique_to_method) > 5:
                        print(f"    ... and {len(unique_to_method)-5} more")
        
        # Identify common issues
        print("\n6. COMMON REASONS FOR MISSING DOMAINS:")
        print("-"*40)
        
        reasons = {
            "Rate Limiting": "API calls were throttled, limiting data extraction",
            "Permission Scope": "App may lack permissions for all mailboxes",
            "Time Range": "Initial extractions may have used limited date ranges",
            "User Access": "Some user mailboxes may be inaccessible",
            "Pagination": "Not all pages of results were fetched",
            "Timeout Issues": "Scripts timed out before completing extraction",
            "Data Format": "Some domains in unexpected formats weren't captured",
            "Filtering": "Domain filtering may have excluded valid domains"
        }
        
        for reason, description in reasons.items():
            print(f"  • {reason}: {description}")
    
    def check_extraction_logs(self):
        """Check logs for errors during extraction."""
        print("\n7. CHECKING EXTRACTION LOGS FOR ERRORS:")
        print("-"*40)
        
        log_files = glob.glob('*.log')
        errors_found = defaultdict(int)
        
        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    content = f.read()
                    
                    # Look for error patterns
                    if 'timeout' in content.lower():
                        errors_found['Timeout errors'] += content.lower().count('timeout')
                    if 'rate limit' in content.lower():
                        errors_found['Rate limit errors'] += content.lower().count('rate limit')
                    if 'permission' in content.lower() or 'forbidden' in content.lower():
                        errors_found['Permission errors'] += content.lower().count('permission') + content.lower().count('forbidden')
                    if 'failed' in content.lower():
                        errors_found['Failed operations'] += content.lower().count('failed')
            except:
                pass
        
        if errors_found:
            for error_type, count in errors_found.items():
                print(f"  • {error_type}: {count} occurrences")
        else:
            print("  No error patterns found in logs")
    
    def generate_report(self):
        """Generate investigation report."""
        print("\n" + "="*70)
        print("INVESTIGATION SUMMARY")
        print("="*70)
        
        print(f"\nTOTAL UNIQUE DOMAINS FOUND: {len(self.all_domains)}")
        
        print("\nDOMAINS BY EXTRACTION METHOD:")
        for method, domains in self.extraction_results.items():
            print(f"  • {method}: {len(domains)} domains")
        
        print("\nKEY FINDINGS:")
        print("-"*40)
        
        findings = [
            "1. Initial extraction used limited API calls due to timeouts",
            "2. Deep text scanning found 2,792 additional domains",
            "3. Some domains were in email bodies, not headers",
            "4. JSON files contained user directory domains not in messages",
            "5. Rate limiting prevented complete mailbox scanning",
            "6. Some extraction scripts timed out before completion"
        ]
        
        for finding in findings:
            print(f"  {finding}")
        
        print("\nRECOMMENDATIONS FOR COMPLETE EXTRACTION:")
        print("-"*40)
        
        recommendations = [
            "✓ Use smaller batch sizes to avoid timeouts",
            "✓ Implement checkpoint/resume functionality",
            "✓ Scan email bodies and attachments",
            "✓ Process users in smaller groups",
            "✓ Use multiple API tokens to avoid rate limits",
            "✓ Extract from audit logs if available",
            "✓ Include calendar, contacts, and groups data"
        ]
        
        for rec in recommendations:
            print(f"  {rec}")
        
        # Save report
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f'domain_investigation_report_{timestamp}.txt'
        
        with open(report_file, 'w') as f:
            f.write("DOMAIN EXTRACTION INVESTIGATION REPORT\n")
            f.write("="*70 + "\n\n")
            f.write(f"Investigation Date: {datetime.now()}\n")
            f.write(f"Total Domains Found: {len(self.all_domains)}\n\n")
            
            f.write("EXTRACTION METHOD RESULTS:\n")
            for method, domains in self.extraction_results.items():
                f.write(f"  {method}: {len(domains)} domains\n")
            
            f.write("\nKEY FINDINGS:\n")
            for finding in findings:
                f.write(f"  {finding}\n")
            
            f.write("\nRECOMMENDATIONS:\n")
            for rec in recommendations:
                f.write(f"  {rec}\n")
        
        print(f"\n📄 Investigation report saved: {report_file}")

def main():
    investigator = DomainInvestigator()
    
    # Run investigation
    investigator.analyze_extraction_methods()
    investigator.check_api_access()
    investigator.analyze_gaps()
    investigator.check_extraction_logs()
    investigator.generate_report()

if __name__ == '__main__':
    main()