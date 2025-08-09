# Google Workspace Email Domain Extractor

This script extracts all domains that are sending emails to your Google Workspace users and domains your users are sending emails to.

## Requirements

1. **Google Cloud Project Setup:**
   - Go to [Google Cloud Console](https://console.cloud.google.com)
   - Create a new project or select existing one
   - Enable the "Admin SDK API"
   - Create OAuth 2.0 credentials (Desktop application type)
   - Download the credentials as `credentials.json`

2. **Google Workspace Admin Access:**
   - You need Global Admin or Reports Admin role
   - Domain-wide delegation is NOT required

3. **Python 3.7+**

## Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Place your `credentials.json` file in the same directory as the script

## Usage

Run the script:
```bash
python extract_email_domains.py
```

On first run:
- A browser window will open
- Sign in with your Google Workspace admin account
- Authorize the application
- The script will save authentication token for future use

## Output

The script will:
1. Display top 50 domains for both sent and received emails
2. Show count of emails for each domain
3. Save complete results to:
   - `sent_domains.csv` - Domains your users send emails to
   - `received_domains.csv` - Domains sending emails to your users

## Configuration

You can modify the `days_back` parameter in the script to analyze different time periods:
```python
fetch_email_domains(days_back=30)  # Analyze last 30 days
```

## Notes

- The script processes Gmail logs which may take time for large organizations
- Results are sorted by email count (highest first)
- Internal domain emails are excluded from results
- The script uses pagination to handle large datasets efficiently