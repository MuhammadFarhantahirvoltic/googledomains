#!/usr/bin/env python3
"""
Merge domain results from multiple CSV files
Enhanced version for orchestrator compatibility
"""

import csv
import os
import sys
import glob
from datetime import datetime
from collections import defaultdict

def merge_csv_files(input_files, output_file):
    """Merge multiple domain CSV files into one."""
    merged_domains = defaultdict(int)
    source_files = []
    
    for file_path in input_files:
        if not os.path.exists(file_path):
            print(f"Warning: {file_path} not found, skipping...")
            continue
            
        print(f"Processing {file_path}...")
        source_files.append(os.path.basename(file_path))
        
        try:
            with open(file_path, 'r', newline='', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                # Handle different CSV formats
                for row in reader:
                    domain = None
                    count = 1
                    
                    # Try different column names
                    if 'domain' in row:
                        domain = row['domain']
                        count = int(row.get('count', 1))
                    elif 'Domain' in row:
                        domain = row['Domain']
                        count = int(row.get('Count', row.get('count', 1)))
                    else:
                        # Try first column as domain
                        keys = list(row.keys())
                        if keys:
                            domain = row[keys[0]]
                            if len(keys) > 1:
                                try:
                                    count = int(row[keys[1]])
                                except ValueError:
                                    count = 1
                    
                    if domain and '@' not in domain:  # Skip email addresses, keep domains only
                        domain = domain.lower().strip()
                        merged_domains[domain] += count
                        
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            continue
    
    # Sort by count (highest first)
    sorted_domains = sorted(
        merged_domains.items(),
        key=lambda x: x[1],
        reverse=True
    )
    
    # Write merged results
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['rank', 'domain', 'count', 'sources'])
        for rank, (domain, count) in enumerate(sorted_domains, 1):
            writer.writerow([rank, domain, count, len(source_files)])
    
    print(f"\nMerged {len(merged_domains)} unique domains into {output_file}")
    return len(merged_domains), sum(merged_domains.values())

def auto_discover_files():
    """Auto-discover domain CSV files in current directory."""
    patterns = [
        '*sent*.csv',
        '*received*.csv', 
        '*domains*.csv',
        '*comprehensive*.csv',
        '*best*.csv'
    ]
    
    discovered_files = []
    for pattern in patterns:
        files = glob.glob(pattern)
        # Filter out already merged files
        files = [f for f in files if not f.startswith('merged_') and not f.startswith('orchestrator_')]
        discovered_files.extend(files)
    
    # Remove duplicates and sort
    return sorted(list(set(discovered_files)))

def main():
    print("Domain Results Merger")
    print("=" * 50)
    
    if len(sys.argv) < 2:
        # Auto-discovery mode
        print("Auto-discovering domain CSV files...")
        input_files = auto_discover_files()
        
        if not input_files:
            print("No domain CSV files found.")
            print("\nUsage: python merge_domain_results.py [output.csv] [input1.csv input2.csv ...]")
            print("\nExample:")
            print("  python merge_domain_results.py merged_domains.csv sent.csv received.csv")
            sys.exit(1)
        
        print(f"Found {len(input_files)} files: {', '.join(input_files)}")
        
        # Generate output filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        sent_files = [f for f in input_files if 'sent' in f.lower()]
        received_files = [f for f in input_files if 'received' in f.lower()]
        
        results = {}
        
        # Merge sent domains
        if sent_files:
            sent_output = f'merged_sent_domains_{timestamp}.csv'
            print(f"\nMerging {len(sent_files)} sent domain files...")
            sent_count, sent_total = merge_csv_files(sent_files, sent_output)
            results['sent'] = {'file': sent_output, 'domains': sent_count, 'total': sent_total}
        
        # Merge received domains  
        if received_files:
            received_output = f'merged_received_domains_{timestamp}.csv'
            print(f"\nMerging {len(received_files)} received domain files...")
            received_count, received_total = merge_csv_files(received_files, received_output)
            results['received'] = {'file': received_output, 'domains': received_count, 'total': received_total}
        
        # Merge all domains
        if input_files:
            all_output = f'merged_all_domains_{timestamp}.csv'
            print(f"\nMerging all {len(input_files)} domain files...")
            all_count, all_total = merge_csv_files(input_files, all_output)
            results['all'] = {'file': all_output, 'domains': all_count, 'total': all_total}
        
        # Print summary
        print("\n" + "=" * 50)
        print("MERGE RESULTS SUMMARY")
        print("=" * 50)
        for category, data in results.items():
            print(f"{category.upper()}: {data['domains']} unique domains, {data['total']} total interactions")
            print(f"  File: {data['file']}")
        
    elif len(sys.argv) == 2:
        # Single output file, auto-discover inputs
        output_file = sys.argv[1]
        input_files = auto_discover_files()
        
        if not input_files:
            print("No domain CSV files found for merging.")
            sys.exit(1)
        
        print(f"Merging {len(input_files)} files into {output_file}")
        domain_count, total_interactions = merge_csv_files(input_files, output_file)
        print(f"Result: {domain_count} unique domains, {total_interactions} total interactions")
    else:
        # Manual file specification
        output_file = sys.argv[1]
        input_files = sys.argv[2:]
        
        print(f"Merging {len(input_files)} files into {output_file}")
        domain_count, total_interactions = merge_csv_files(input_files, output_file)
        print(f"Result: {domain_count} unique domains, {total_interactions} total interactions")

if __name__ == '__main__':
    main()