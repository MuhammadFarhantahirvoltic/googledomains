#!/usr/bin/env python3
"""Process exported Microsoft 365 message trace CSV."""

import csv
import sys
from collections import defaultdict
from datetime import datetime

def process_csv(filename):
    """Process exported message trace CSV."""
    sent_domains = defaultdict(int)
    received_domains = defaultdict(int)
    
    try:
        with open(filename, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            
            # Try to detect column names
            headers = reader.fieldnames
            print(f"Found columns: {headers}")
            
            # Common column name variations
            sender_cols = ['SenderAddress', 'Sender Address', 'sender', 'From']
            recipient_cols = ['RecipientAddress', 'Recipient Address', 'recipient', 'To']
            
            sender_col = None
            recipient_col = None
            
            for col in sender_cols:
                if col in headers:
                    sender_col = col
                    break
            
            for col in recipient_cols:
                if col in headers:
                    recipient_col = col
                    break
            
            if not sender_col and not recipient_col:
                print("Could not find sender or recipient columns.")
                print("Please check your CSV format.")
                return
            
            for row in reader:
                # Extract sender domain
                if sender_col and row.get(sender_col):
                    email = row[sender_col]
                    if '@' in email:
                        domain = email.split('@')[1].lower()
                        received_domains[domain] += 1
                
                # Extract recipient domain
                if recipient_col and row.get(recipient_col):
                    email = row[recipient_col]
                    if '@' in email:
                        domain = email.split('@')[1].lower()
                        sent_domains[domain] += 1
        
        # Display results
        print("\n" + "="*60)
        print("DOMAIN EXTRACTION RESULTS")
        print("="*60)
        
        print(f"\nTop 20 Domains You Send To:")
        print("-" * 40)
        for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain}: {count} emails")
        
        print(f"\nTop 20 Domains Sending To You:")
        print("-" * 40)
        for domain, count in sorted(received_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain}: {count} emails")
        
        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        with open(f'sent_domains_{timestamp}.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['domain', 'count'])
            for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True):
                writer.writerow([domain, count])
        
        with open(f'received_domains_{timestamp}.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['domain', 'count'])
            for domain, count in sorted(received_domains.items(), key=lambda x: x[1], reverse=True):
                writer.writerow([domain, count])
        
        print(f"\nTotal unique sent domains: {len(sent_domains)}")
        print(f"Total unique received domains: {len(received_domains)}")
        print(f"\nResults saved to:")
        print(f"  - sent_domains_{timestamp}.csv")
        print(f"  - received_domains_{timestamp}.csv")
        
    except Exception as e:
        print(f"Error processing CSV: {e}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python process_m365_export.py <csv_file>")
        sys.exit(1)
    
    process_csv(sys.argv[1])