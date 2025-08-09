# Google Workspace Email Domain Tracker v2

This enhanced version tracks ALL domains over time, removes duplicates, and maintains a cumulative database sorted by date.

## Features

- **Cumulative tracking**: Maintains a complete history of all domains
- **Duplicate removal**: Each domain appears only once in the CSV
- **Date tracking**: Records first seen and last seen dates for each domain
- **Count tracking**: Total email count for each domain
- **Sorted output**: CSV files are sorted by last seen date (newest first)
- **Daily updates**: Can be scheduled to run automatically
- **Incremental updates**: Only fetches new data, preserving history

## CSV File Structure

The script creates two main CSV files that are continuously updated:

### `all_sent_domains.csv`
Contains all domains your users have sent emails to:
- **domain**: The domain name
- **first_seen**: Date when this domain was first encountered
- **last_seen**: Date when this domain was last active
- **total_count**: Total number of emails sent to this domain

### `all_received_domains.csv`
Contains all domains that have sent emails to your users:
- **domain**: The domain name
- **first_seen**: Date when this domain was first encountered
- **last_seen**: Date when this domain was last active
- **total_count**: Total number of emails received from this domain

## Usage

### Manual Run
```bash
python extract_email_domains_v2.py
```

### Automatic Daily Run

#### Option 1: Using Cron (Linux/Mac)
```bash
# Run the setup script
./setup_cron.sh
```
This will schedule the script to run daily at 2 AM.

#### Option 2: Manual Scheduling
Run the scheduler script:
```bash
python schedule_domain_extraction.py
```

#### Option 3: Using Task Scheduler (Windows)
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger to Daily
4. Set action to start program: `python.exe`
5. Add arguments: `C:\path\to\schedule_domain_extraction.py`

## Configuration

Edit `extract_email_domains_v2.py` to change:
- `days_back=1` - Number of days to look back (default: 1 day for daily runs)

## Output Files

1. **Main CSV files** (continuously updated):
   - `all_sent_domains.csv` - All domains sorted by last seen date
   - `all_received_domains.csv` - All domains sorted by last seen date

2. **Daily summary**:
   - `domain_summary_YYYYMMDD.txt` - Daily report with statistics

3. **Logs**:
   - `logs/domain_extraction_YYYYMMDD.log` - Execution logs

## How It Works

1. **First Run**: Fetches data and creates initial CSV files
2. **Subsequent Runs**: 
   - Loads existing CSV files
   - Fetches only new data (last 1 day by default)
   - Updates existing domains with new counts and dates
   - Adds new domains with current date
   - Saves updated CSV sorted by last seen date

## Example Output

```csv
domain,first_seen,last_seen,total_count
example.com,2024-01-01 10:00:00,2024-01-15 14:30:00,250
company.org,2024-01-02 11:00:00,2024-01-15 13:20:00,180
newdomain.net,2024-01-15 09:00:00,2024-01-15 09:00:00,5
```

Domains are sorted with most recently active at the top.