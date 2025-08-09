#!/usr/bin/env python3
"""
Automatic extraction attempting all possible methods
"""

import requests
import json
import csv
from datetime import datetime, timedelta
from collections import defaultdict
import time

# Credentials
USERNAME = "awais@wowoutreachbloom.com"
PASSWORD = "70izJm7-zLWD"
TENANT = "wowoutreachbloom.com"

# Global tracking
all_sent_domains = defaultdict(int)
all_received_domains = defaultdict(int)
processed_users = []
total_messages = 0

def get_token_for_scope(scope_type="graph"):
    """Get token with different scopes."""
    print(f"\nGetting token for {scope_type}...")
    
    token_url = f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/token"
    
    # Try different client IDs and scopes
    attempts = [
        {
            'client_id': 'd3590ed6-52b3-4102-aeff-aad2292ab01c',  # Office
            'scope': 'https://graph.microsoft.com/.default'
        },
        {
            'client_id': '00000003-0000-0000-c000-000000000000',  # Graph
            'scope': 'https://graph.microsoft.com/.default'
        },
        {
            'client_id': '1fec8e78-bce4-4aaf-ab1b-5451cc387264',  # Teams
            'scope': 'https://graph.microsoft.com/.default'
        }
    ]
    
    for attempt in attempts:
        data = {
            'grant_type': 'password',
            'username': USERNAME,
            'password': PASSWORD,
            'client_id': attempt['client_id'],
            'scope': attempt['scope']
        }
        
        try:
            response = requests.post(token_url, data=data, timeout=30)
            if response.status_code == 200:
                token_data = response.json()
                print(f"  ✓ Got token with client: {attempt['client_id'][:8]}...")
                return token_data.get('access_token')
        except:
            continue
    
    return None

def try_get_users(token):
    """Try to get user list."""
    print("\nAttempting to get user list...")
    headers = {'Authorization': f'Bearer {token}'}
    
    # Try different endpoints
    endpoints = [
        "https://graph.microsoft.com/v1.0/users",
        "https://graph.microsoft.com/v1.0/users?$select=id,mail,userPrincipalName",
        "https://graph.microsoft.com/beta/users",
        "https://graph.microsoft.com/v1.0/me/people",
        "https://graph.microsoft.com/v1.0/groups",
        "https://graph.microsoft.com/v1.0/contacts"
    ]
    
    for endpoint in endpoints:
        try:
            response = requests.get(endpoint, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'value' in data and data['value']:
                    print(f"  ✓ Found data at: {endpoint}")
                    return data['value']
        except:
            continue
    
    return []

def get_shared_mailboxes(token):
    """Try to get shared mailboxes."""
    print("\nChecking for shared mailboxes...")
    headers = {'Authorization': f'Bearer {token}'}
    
    try:
        # Try to get mail folders that might be shared
        response = requests.get(
            "https://graph.microsoft.com/v1.0/me/mailFolders",
            headers=headers
        )
        if response.status_code == 200:
            folders = response.json().get('value', [])
            print(f"  Found {len(folders)} mail folders")
            return folders
    except:
        pass
    
    return []

def extract_from_reports(token):
    """Try to get email activity reports."""
    print("\nAttempting to access email activity reports...")
    headers = {'Authorization': f'Bearer {token}'}
    
    # Try different report endpoints
    reports = [
        "https://graph.microsoft.com/v1.0/reports/getEmailActivityUserDetail(period='D7')",
        "https://graph.microsoft.com/v1.0/reports/getEmailActivityCounts(period='D7')",
        "https://graph.microsoft.com/v1.0/reports/getEmailActivityUserCounts(period='D7')",
        "https://graph.microsoft.com/beta/reports/getEmailActivityUserDetail(period='D30')"
    ]
    
    for report_url in reports:
        try:
            response = requests.get(report_url, headers=headers, timeout=30)
            if response.status_code == 200:
                print(f"  ✓ Got report data from: {report_url}")
                # Reports come as CSV
                return response.text
        except:
            continue
    
    return None

def search_messages(token, search_term="*"):
    """Search for messages across the organization."""
    print(f"\nSearching for messages with term: {search_term}")
    headers = {'Authorization': f'Bearer {token}'}
    
    # Try search endpoint
    search_url = "https://graph.microsoft.com/v1.0/me/messages"
    params = {
        '$search': f'"{search_term}"',
        '$select': 'sender,toRecipients,subject,receivedDateTime',
        '$top': 250
    }
    
    try:
        response = requests.get(search_url, headers=headers, params=params)
        if response.status_code == 200:
            data = response.json()
            messages = data.get('value', [])
            print(f"  Found {len(messages)} messages")
            return messages
    except:
        pass
    
    return []

def get_all_messages_paginated(token):
    """Get all messages with pagination."""
    print("\nFetching all available messages...")
    headers = {'Authorization': f'Bearer {token}'}
    
    all_messages = []
    
    # Try different time ranges
    for days in [7, 30, 90, 365]:
        start_date = (datetime.utcnow() - timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%SZ')
        
        url = "https://graph.microsoft.com/v1.0/me/messages"
        params = {
            '$filter': f"receivedDateTime ge {start_date}",
            '$select': 'sender,toRecipients,ccRecipients,bccRecipients,subject,receivedDateTime',
            '$top': 999,
            '$orderby': 'receivedDateTime desc'
        }
        
        page = 1
        while url and page <= 20:  # Get up to 20 pages
            try:
                if page == 1:
                    response = requests.get(url, headers=headers, params=params, timeout=30)
                else:
                    response = requests.get(url, headers=headers, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    messages = data.get('value', [])
                    all_messages.extend(messages)
                    
                    print(f"  Page {page}: {len(messages)} messages (Total: {len(all_messages)})")
                    
                    # Get next page
                    url = data.get('@odata.nextLink')
                    page += 1
                    
                    # Limit for performance
                    if len(all_messages) >= 5000:
                        print("  Reached 5000 message limit")
                        break
                else:
                    break
                    
            except Exception as e:
                print(f"  Error: {e}")
                break
        
        if all_messages:
            break
    
    return all_messages

def process_messages(messages):
    """Process messages to extract domains."""
    global total_messages
    
    for message in messages:
        total_messages += 1
        
        # Process sender
        sender = message.get('sender', {}).get('emailAddress', {}).get('address', '')
        if '@' in sender:
            domain = sender.split('@')[1].lower()
            if domain != TENANT:
                all_received_domains[domain] += 1
        
        # Process recipients
        recipients = []
        recipients.extend(message.get('toRecipients', []))
        recipients.extend(message.get('ccRecipients', []))
        recipients.extend(message.get('bccRecipients', []))
        
        for recipient in recipients:
            email = recipient.get('emailAddress', {}).get('address', '')
            if '@' in email:
                domain = email.split('@')[1].lower()
                if domain != TENANT:
                    all_sent_domains[domain] += 1

def get_calendar_attendees(token):
    """Extract domains from calendar events."""
    print("\nChecking calendar events for additional domains...")
    headers = {'Authorization': f'Bearer {token}'}
    
    try:
        # Get calendar events
        response = requests.get(
            "https://graph.microsoft.com/v1.0/me/calendar/events?$top=250",
            headers=headers
        )
        
        if response.status_code == 200:
            events = response.json().get('value', [])
            print(f"  Found {len(events)} calendar events")
            
            for event in events:
                # Process attendees
                attendees = event.get('attendees', [])
                for attendee in attendees:
                    email = attendee.get('emailAddress', {}).get('address', '')
                    if '@' in email:
                        domain = email.split('@')[1].lower()
                        if domain != TENANT:
                            all_received_domains[domain] += 1
            
            return len(events)
    except:
        pass
    
    return 0

def get_contacts(token):
    """Get domains from contacts."""
    print("\nExtracting domains from contacts...")
    headers = {'Authorization': f'Bearer {token}'}
    
    try:
        response = requests.get(
            "https://graph.microsoft.com/v1.0/me/contacts?$top=999",
            headers=headers
        )
        
        if response.status_code == 200:
            contacts = response.json().get('value', [])
            print(f"  Found {len(contacts)} contacts")
            
            for contact in contacts:
                emails = contact.get('emailAddresses', [])
                for email_obj in emails:
                    email = email_obj.get('address', '')
                    if '@' in email:
                        domain = email.split('@')[1].lower()
                        if domain != TENANT:
                            all_received_domains[domain] += 1
            
            return len(contacts)
    except:
        pass
    
    return 0

def save_comprehensive_results():
    """Save all results."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Save sent domains
    if all_sent_domains:
        sent_file = f'final_sent_domains_{timestamp}.csv'
        with open(sent_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'count'])
            for rank, (domain, count) in enumerate(sorted(all_sent_domains.items(), key=lambda x: x[1], reverse=True), 1):
                writer.writerow([rank, domain, count])
        print(f"\n✓ Sent domains saved: {sent_file}")
    
    # Save received domains
    if all_received_domains:
        received_file = f'final_received_domains_{timestamp}.csv'
        with open(received_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['rank', 'domain', 'count'])
            for rank, (domain, count) in enumerate(sorted(all_received_domains.items(), key=lambda x: x[1], reverse=True), 1):
                writer.writerow([rank, domain, count])
        print(f"✓ Received domains saved: {received_file}")
    
    # Save detailed report
    report_file = f'extraction_report_{timestamp}.txt'
    with open(report_file, 'w') as f:
        f.write("="*60 + "\n")
        f.write("COMPREHENSIVE DOMAIN EXTRACTION REPORT\n")
        f.write("="*60 + "\n\n")
        f.write(f"Organization: {TENANT}\n")
        f.write(f"Date: {datetime.now()}\n")
        f.write(f"Total messages processed: {total_messages}\n\n")
        
        f.write("TOP 50 DOMAINS YOU SEND TO:\n")
        f.write("-"*40 + "\n")
        for i, (domain, count) in enumerate(sorted(all_sent_domains.items(), key=lambda x: x[1], reverse=True)[:50], 1):
            f.write(f"{i:3}. {domain:35} {count:5} emails\n")
        
        f.write("\nTOP 50 DOMAINS SENDING TO YOU:\n")
        f.write("-"*40 + "\n")
        for i, (domain, count) in enumerate(sorted(all_received_domains.items(), key=lambda x: x[1], reverse=True)[:50], 1):
            f.write(f"{i:3}. {domain:35} {count:5} emails\n")
        
        f.write(f"\nTotal unique sent domains: {len(all_sent_domains)}\n")
        f.write(f"Total unique received domains: {len(all_received_domains)}\n")
    
    print(f"✓ Report saved: {report_file}")

def main():
    print("="*60)
    print("AUTOMATIC COMPREHENSIVE DOMAIN EXTRACTION")
    print("="*60)
    
    # Get token
    token = get_token_for_scope()
    if not token:
        print("Failed to get token")
        return
    
    # Method 1: Get all paginated messages
    messages = get_all_messages_paginated(token)
    if messages:
        print(f"\n✓ Processing {len(messages)} messages...")
        process_messages(messages)
    
    # Method 2: Search messages
    search_results = search_messages(token, "*")
    if search_results:
        print(f"✓ Processing {len(search_results)} search results...")
        process_messages(search_results)
    
    # Method 3: Get users (if possible)
    users = try_get_users(token)
    if users:
        print(f"\n✓ Found {len(users)} users/contacts")
        for user in users[:100]:  # Process first 100
            if user.get('mail'):
                email = user['mail']
                if '@' in email:
                    domain = email.split('@')[1].lower()
                    if domain != TENANT:
                        all_received_domains[domain] += 1
    
    # Method 4: Calendar events
    calendar_count = get_calendar_attendees(token)
    
    # Method 5: Contacts
    contacts_count = get_contacts(token)
    
    # Method 6: Try reports
    report_data = extract_from_reports(token)
    if report_data:
        print("✓ Got report data")
    
    # Method 7: Get shared mailboxes
    shared = get_shared_mailboxes(token)
    
    # Display results
    print("\n" + "="*60)
    print("EXTRACTION COMPLETE")
    print("="*60)
    
    print(f"\nStatistics:")
    print(f"  Total messages: {total_messages}")
    print(f"  Calendar events: {calendar_count}")
    print(f"  Contacts: {contacts_count}")
    
    if all_sent_domains:
        print(f"\n📤 TOP 20 DOMAINS YOU SEND TO:")
        for domain, count in sorted(all_sent_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain:30} {count:5} emails")
    
    if all_received_domains:
        print(f"\n📥 TOP 20 DOMAINS SENDING TO YOU:")
        for domain, count in sorted(all_received_domains.items(), key=lambda x: x[1], reverse=True)[:20]:
            print(f"  {domain:30} {count:5} emails")
    
    print(f"\nSummary:")
    print(f"  Unique sent domains: {len(all_sent_domains)}")
    print(f"  Unique received domains: {len(all_received_domains)}")
    
    # Save results
    save_comprehensive_results()

if __name__ == '__main__':
    main()