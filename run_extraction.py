#!/usr/bin/env python3
"""
Microsoft 365 Email Domain Extractor
This script will guide you through extracting email domains from Microsoft 365.
"""

import os
import sys

def main():
    print("\n" + "="*60)
    print("Microsoft 365 Email Domain Extractor")
    print("="*60)
    print("\nYou have provided:")
    print("Email: awais@wowoutreachbloom.com")
    print("Password: 70izJm7-zLWD")
    
    print("\n" + "="*60)
    print("IMPORTANT: Direct password authentication is restricted")
    print("="*60)
    
    print("\nTo extract domains from Microsoft 365, you have these options:")
    
    print("\n1. POWERSHELL METHOD (Recommended for Admins)")
    print("-" * 40)
    print("Run this command in PowerShell:")
    print("\n$password = ConvertTo-SecureString '70izJm7-zLWD' -AsPlainText -Force")
    print("$credential = New-Object System.Management.Automation.PSCredential('awais@wowoutreachbloom.com', $password)")
    print("Connect-ExchangeOnline -Credential $credential")
    print("Get-MessageTrace -StartDate (Get-Date).AddDays(-7) -EndDate (Get-Date) | Export-Csv messages.csv")
    
    print("\n2. WEB BROWSER METHOD")
    print("-" * 40)
    print("a. Go to: https://admin.exchange.microsoft.com")
    print("b. Sign in with your admin account")
    print("c. Navigate to: Mail flow > Message trace")
    print("d. Export the data as CSV")
    
    print("\n3. GRAPH EXPLORER METHOD") 
    print("-" * 40)
    print("a. Go to: https://developer.microsoft.com/graph/graph-explorer")
    print("b. Sign in with: awais@wowoutreachbloom.com")
    print("c. Run query: GET https://graph.microsoft.com/v1.0/me/messages")
    print("d. Export the results")
    
    print("\n4. AZURE APP REGISTRATION METHOD")
    print("-" * 40)
    print("If you want automated extraction:")
    print("a. Create an app registration in Azure AD")
    print("b. Grant Mail.Read permissions")
    print("c. Use the provided scripts with your app credentials")
    
    print("\n" + "="*60)
    print("NEXT STEPS")
    print("="*60)
    print("\nFor immediate results, I recommend:")
    print("1. Use the PowerShell method if you have PowerShell installed")
    print("2. Use the web browser method for a quick manual export")
    print("\nWould you like me to create a script to process the exported CSV?")
    
    choice = input("\nCreate CSV processor script? (y/n): ").lower()
    
    if choice == 'y':
        create_csv_processor()
        print("\nCreated: process_m365_export.py")
        print("After exporting your data, run: python process_m365_export.py <your_csv_file>")

def create_csv_processor():
    """Create a script to process exported Microsoft 365 data."""
    script_content = '''#!/usr/bin/env python3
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
        print("\\n" + "="*60)
        print("DOMAIN EXTRACTION RESULTS")
        print("="*60)
        
        print(f"\\nTop 20 Domains You Send To:")
        print("-" * 40)
        for domain, count in sorted(sent_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain}: {count} emails")
        
        print(f"\\nTop 20 Domains Sending To You:")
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
        
        print(f"\\nTotal unique sent domains: {len(sent_domains)}")
        print(f"Total unique received domains: {len(received_domains)}")
        print(f"\\nResults saved to:")
        print(f"  - sent_domains_{timestamp}.csv")
        print(f"  - received_domains_{timestamp}.csv")
        
    except Exception as e:
        print(f"Error processing CSV: {e}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python process_m365_export.py <csv_file>")
        sys.exit(1)
    
    process_csv(sys.argv[1])
'''
    
    with open('process_m365_export.py', 'w') as f:
        f.write(script_content)

if __name__ == '__main__':
    main()