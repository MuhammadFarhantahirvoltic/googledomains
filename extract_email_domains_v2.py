import os
import csv
import pickle
from collections import defaultdict
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Define the SCOPES
SCOPES = ['https://www.googleapis.com/auth/admin.reports.audit.readonly']

def authenticate_google_account():
    """Authenticate and return Google credentials."""
    creds = None
    
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    
    return creds

def extract_domain(email):
    """Extract domain from email address."""
    if '@' in email:
        return email.split('@')[1].lower()
    return None

def load_existing_domains(filename):
    """Load existing domains from CSV file."""
    domains = {}
    if os.path.exists(filename):
        with open(filename, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                domain = row['domain']
                first_seen = row['first_seen']
                last_seen = row['last_seen']
                total_count = int(row['total_count'])
                domains[domain] = {
                    'first_seen': first_seen,
                    'last_seen': last_seen,
                    'total_count': total_count
                }
    return domains

def save_domains_to_csv(domains, filename):
    """Save domains to CSV file sorted by last_seen date."""
    # Sort domains by last_seen date (newest first)
    sorted_domains = sorted(
        domains.items(),
        key=lambda x: datetime.strptime(x[1]['last_seen'], '%Y-%m-%d %H:%M:%S'),
        reverse=True
    )
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['domain', 'first_seen', 'last_seen', 'total_count'])
        for domain, data in sorted_domains:
            writer.writerow([
                domain,
                data['first_seen'],
                data['last_seen'],
                data['total_count']
            ])

def fetch_email_domains(days_back=1):
    """Fetch email activity and extract domains."""
    creds = authenticate_google_account()
    service = build('admin', 'reports_v1', credentials=creds)
    
    # Calculate start time
    start_time = (datetime.utcnow() - timedelta(days=days_back)).isoformat() + 'Z'
    current_time = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    
    sent_domains = defaultdict(int)
    received_domains = defaultdict(int)
    
    page_token = None
    total_processed = 0
    
    print(f"Fetching email activity for the last {days_back} days...")
    
    while True:
        try:
            # Fetch Gmail logs
            results = service.activities().list(
                userKey='all',
                applicationName='gmail',
                startTime=start_time,
                maxResults=1000,
                pageToken=page_token
            ).execute()
            
            if 'items' in results:
                for activity in results['items']:
                    total_processed += 1
                    
                    # Get actor (sender) email
                    actor_email = activity.get('actor', {}).get('email', '')
                    actor_domain = extract_domain(actor_email)
                    
                    # Process events
                    for event in activity.get('events', []):
                        event_name = event.get('name', '')
                        
                        # Look for email send/receive events
                        if event_name in ['email_sent', 'email_received', 'message_sent', 'message_received']:
                            for param in event.get('parameters', []):
                                param_name = param.get('name', '')
                                param_value = param.get('value', '')
                                
                                # Extract recipient domains for sent emails
                                if param_name in ['destination_address', 'to', 'recipient']:
                                    domain = extract_domain(param_value)
                                    if domain and domain != actor_domain:
                                        sent_domains[domain] += 1
                                
                                # Extract sender domains for received emails
                                elif param_name in ['source_address', 'from', 'sender']:
                                    domain = extract_domain(param_value)
                                    if domain and domain != actor_domain:
                                        received_domains[domain] += 1
                
                print(f"Processed {total_processed} activities...")
            
            # Check for next page
            page_token = results.get('nextPageToken')
            if not page_token:
                break
                
        except HttpError as error:
            print(f"An error occurred: {error}")
            break
    
    return dict(sent_domains), dict(received_domains), current_time

def update_domain_database(new_domains, existing_domains, current_time):
    """Update existing domains with new data."""
    for domain, count in new_domains.items():
        if domain in existing_domains:
            # Update existing domain
            existing_domains[domain]['last_seen'] = current_time
            existing_domains[domain]['total_count'] += count
        else:
            # Add new domain
            existing_domains[domain] = {
                'first_seen': current_time,
                'last_seen': current_time,
                'total_count': count
            }
    return existing_domains

def main():
    """Main function to run the domain extraction."""
    print("Google Workspace Email Domain Extractor v2")
    print("=" * 50)
    
    try:
        # Load existing domain data
        print("Loading existing domain data...")
        sent_domains_db = load_existing_domains('all_sent_domains.csv')
        received_domains_db = load_existing_domains('all_received_domains.csv')
        
        print(f"Found {len(sent_domains_db)} existing sent domains")
        print(f"Found {len(received_domains_db)} existing received domains")
        
        # Fetch new domains (last 1 day by default, change as needed)
        new_sent, new_received, current_time = fetch_email_domains(days_back=1)
        
        print(f"\nFound {len(new_sent)} unique domains in sent emails")
        print(f"Found {len(new_received)} unique domains in received emails")
        
        # Update databases
        sent_domains_db = update_domain_database(new_sent, sent_domains_db, current_time)
        received_domains_db = update_domain_database(new_received, received_domains_db, current_time)
        
        # Save updated databases
        print("\nSaving updated domain databases...")
        save_domains_to_csv(sent_domains_db, 'all_sent_domains.csv')
        save_domains_to_csv(received_domains_db, 'all_received_domains.csv')
        
        # Create summary report
        print("\n" + "=" * 50)
        print("SUMMARY REPORT")
        print("=" * 50)
        print(f"Total unique domains your users send to: {len(sent_domains_db)}")
        print(f"Total unique domains sending to your users: {len(received_domains_db)}")
        print(f"Last update: {current_time}")
        
        # Show recently active domains (last 7 days)
        recent_cutoff = datetime.utcnow() - timedelta(days=7)
        recent_sent = [d for d, data in sent_domains_db.items() 
                      if datetime.strptime(data['last_seen'], '%Y-%m-%d %H:%M:%S') > recent_cutoff]
        recent_received = [d for d, data in received_domains_db.items() 
                          if datetime.strptime(data['last_seen'], '%Y-%m-%d %H:%M:%S') > recent_cutoff]
        
        print(f"\nDomains active in last 7 days:")
        print(f"  Sent to: {len(recent_sent)} domains")
        print(f"  Received from: {len(recent_received)} domains")
        
        # Create daily summary file
        summary_filename = f"domain_summary_{datetime.utcnow().strftime('%Y%m%d')}.txt"
        with open(summary_filename, 'w') as f:
            f.write(f"Domain Summary Report - {current_time}\n")
            f.write("=" * 50 + "\n")
            f.write(f"Total unique domains your users send to: {len(sent_domains_db)}\n")
            f.write(f"Total unique domains sending to your users: {len(received_domains_db)}\n")
            f.write(f"\nNew domains found today:\n")
            f.write(f"  Sent to: {len(new_sent)} domains\n")
            f.write(f"  Received from: {len(new_received)} domains\n")
        
        print(f"\nDaily summary saved to: {summary_filename}")
        print("\nAll domains saved to:")
        print("  - all_sent_domains.csv (sorted by last seen date)")
        print("  - all_received_domains.csv (sorted by last seen date)")
        
    except Exception as e:
        print(f"Error: {e}")
        print("\nMake sure you have:")
        print("1. Created credentials.json from Google Cloud Console")
        print("2. Enabled Admin SDK API")
        print("3. Have proper admin permissions")

if __name__ == '__main__':
    main()