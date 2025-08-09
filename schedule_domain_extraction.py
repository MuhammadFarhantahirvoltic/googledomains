#!/usr/bin/env python3
"""
Scheduler for running domain extraction daily
Can be run manually or scheduled with cron/Task Scheduler
"""

import os
import sys
import logging
from datetime import datetime
import subprocess

# Setup logging
log_dir = 'logs'
if not os.path.exists(log_dir):
    os.makedirs(log_dir)

log_filename = os.path.join(log_dir, f'domain_extraction_{datetime.now().strftime("%Y%m%d")}.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)

def run_extraction():
    """Run the domain extraction script."""
    try:
        logging.info("Starting domain extraction process...")
        
        # Run the extraction script
        result = subprocess.run(
            [sys.executable, 'extract_email_domains_v2.py'],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            logging.info("Domain extraction completed successfully")
            logging.info(f"Output:\n{result.stdout}")
        else:
            logging.error(f"Domain extraction failed with error:\n{result.stderr}")
            
    except Exception as e:
        logging.error(f"Error running extraction: {e}")

if __name__ == '__main__':
    run_extraction()