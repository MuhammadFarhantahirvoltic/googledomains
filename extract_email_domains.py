import os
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

def fetch_email_domains(days_back=7):
    """Fetch email activity and extract domains."""
    creds = authenticate_google_account()
    service = build('admin', 'reports_v1', credentials=creds)
    
    # Calculate start time
    start_time = (datetime.utcnow() - timedelta(days=days_back)).isoformat() + 'Z'
    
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
                                    if domain and domain != extract_domain(actor_email):
                                        sent_domains[domain] += 1
                                
                                # Extract sender domains for received emails
                                elif param_name in ['source_address', 'from', 'sender']:
                                    domain = extract_domain(param_value)
                                    if domain and domain != extract_domain(actor_email):
                                        received_domains[domain] += 1
                
                print(f"Processed {total_processed} activities...")
            
            # Check for next page
            page_token = results.get('nextPageToken')
            if not page_token:
                break
                
        except HttpError as error:
            print(f"An error occurred: {error}")
            break
    
    return dict(sent_domains), dict(received_domains)

def main():
    """Main function to run the domain extraction."""
    print("Google Workspace Email Domain Extractor")
    print("=" * 40)
    
    try:
        # Fetch domains from the last 7 days (you can adjust this)
        sent_domains, received_domains = fetch_email_domains(days_back=7)
        
        # Sort domains by count
        sent_sorted = sorted(sent_domains.items(), key=lambda x: x[1], reverse=True)
        received_sorted = sorted(received_domains.items(), key=lambda x: x[1], reverse=True)
        
        # Display results
        print("\n" + "=" * 40)
        print("DOMAINS YOUR USERS ARE SENDING EMAILS TO:")
        print("=" * 40)
        if sent_sorted:
            for domain, count in sent_sorted[:50]:  # Top 50 domains
                print(f"{domain:<40} Count: {count}")
        else:
            print("No outgoing email domains found.")
        
        print("\n" + "=" * 40)
        print("DOMAINS SENDING EMAILS TO YOUR USERS:")
        print("=" * 40)
        if received_sorted:
            for domain, count in received_sorted[:50]:  # Top 50 domains
                print(f"{domain:<40} Count: {count}")
        else:
            print("No incoming email domains found.")
        
        # Save to CSV files
        print("\n" + "=" * 40)
        print("Saving results to CSV files...")
        
        with open('sent_domains.csv', 'w') as f:
            f.write("Domain,Count\n")
            for domain, count in sent_sorted:
                f.write(f"{domain},{count}\n")
        
        with open('received_domains.csv', 'w') as f:
            f.write("Domain,Count\n")
            for domain, count in received_sorted:
                f.write(f"{domain},{count}\n")
        
        print("Results saved to sent_domains.csv and received_domains.csv")
        
    except Exception as e:
        print(f"Error: {e}")
        print("\nMake sure you have:")
        print("1. Created credentials.json from Google Cloud Console")
        print("2. Enabled Admin SDK API")
        print("3. Have proper admin permissions")

if __name__ == '__main__':
    main()