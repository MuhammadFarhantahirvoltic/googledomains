#!/bin/bash
# Setup script for scheduling daily domain extraction

echo "Setting up daily domain extraction..."

# Get the current directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Create cron job to run daily at 2 AM
CRON_JOB="0 2 * * * cd $SCRIPT_DIR && /usr/bin/python3 schedule_domain_extraction.py >> logs/cron.log 2>&1"

# Check if cron job already exists
(crontab -l 2>/dev/null | grep -q "schedule_domain_extraction.py") && {
    echo "Cron job already exists. Removing old job..."
    (crontab -l 2>/dev/null | grep -v "schedule_domain_extraction.py") | crontab -
}

# Add new cron job
(crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -

echo "Cron job added successfully!"
echo "Domain extraction will run daily at 2 AM"
echo ""
echo "To view current cron jobs: crontab -l"
echo "To remove the cron job: crontab -l | grep -v 'schedule_domain_extraction.py' | crontab -"
echo ""
echo "You can also run manually: python3 extract_email_domains_v2.py"