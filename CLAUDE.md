# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an email domain tracking system that supports both Google Workspace and Microsoft 365 environments. The system extracts domains from email logs to track communication patterns and maintain cumulative databases of email activity.

## Commands

### Installation
```bash
# For Google Workspace version
pip install -r requirements.txt

# For Microsoft 365 version
pip install -r requirements_m365.txt
```

### Running the Scripts

**Google Workspace Basic Version:**
```bash
python extract_email_domains.py
```

**Google Workspace v2 (Cumulative Tracking):**
```bash
python extract_email_domains_v2.py
```

**Microsoft 365 Version:**
```bash
python extract_email_domains_microsoft365.py
```

**Enterprise Version (Multi-threading):**
```bash
python extract_email_domains_enterprise.py
```

### Automation Setup
```bash
# Linux/Mac - Set up daily cron job
./setup_cron.sh

# Or use Python scheduler
python schedule_domain_extraction.py
```

### Merging Results
```bash
python merge_domain_results.py
```

## Architecture

### Core Components

1. **Authentication Module**: 
   - Google Workspace: OAuth 2.0 flow with `token.pickle` storage
   - Microsoft 365: MSAL authentication with tenant/client configuration

2. **Data Processing Pipeline**:
   - Fetches email logs via API (Admin SDK for Google, Graph API for Microsoft)
   - Extracts domains from email addresses
   - Maintains cumulative CSV databases with first_seen/last_seen timestamps
   - Implements duplicate removal and count aggregation

3. **Storage Structure**:
   - **Sent domains**: `all_sent_domains.csv` (domains users send to)
   - **Received domains**: `all_received_domains.csv` (domains sending to users)
   - CSV format: `domain,first_seen,last_seen,total_count`

4. **Enterprise Features** (in enterprise version):
   - Multi-threading with ThreadPoolExecutor
   - Progress tracking and checkpoint system for resume capability
   - Batch processing with configurable parameters
   - Automatic retry with exponential backoff

### Key Configuration Files

- **Google Workspace**: Requires `credentials.json` from Google Cloud Console
- **Microsoft 365**: Requires `azure_config.json` with tenant/client details
- **Admin emails**: Listed in `admin_emails_example.txt` for batch processing

### Important Implementation Details

- Scripts exclude internal domain emails from results
- Data is fetched incrementally (default: last 1 day for v2)
- CSV files are sorted by last_seen date (newest first)
- Enterprise version includes checkpoint recovery for interrupted operations
- API rate limiting is handled with configurable delays