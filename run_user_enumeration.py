#!/usr/bin/env python3
"""
Batch runner for the user enumeration script with configuration file support
"""

import asyncio
import os
import sys
from agent2_users import main as enumeration_main
import argparse

def load_config():
    """Load configuration from config.py if it exists"""
    try:
        import config
        return config.AZURE_CONFIG, config.SCRIPT_CONFIG
    except ImportError:
        print("Config file not found. Please copy config_example.py to config.py and fill in your details.")
        return None, None

async def run_enumeration_with_config():
    """Run enumeration using configuration file"""
    azure_config, script_config = load_config()
    
    if not azure_config:
        print("Please set up your configuration file first.")
        return
    
    # Override sys.argv to pass config to the main script
    original_argv = sys.argv.copy()
    
    sys.argv = [
        'agent2_users.py',
        '--client-id', azure_config['CLIENT_ID'],
        '--client-secret', azure_config['CLIENT_SECRET'],
        '--tenant-id', azure_config['TENANT_ID'],
        '--output', script_config.get('OUTPUT_FILE', 'users_database.json'),
        '--max-concurrent', str(script_config.get('MAX_CONCURRENT_REQUESTS', 10)),
        '--page-size', str(script_config.get('PAGE_SIZE', 999))
    ]
    
    if script_config.get('ACTIVE_USERS_ONLY', True):
        sys.argv.append('--active-only')
    
    try:
        await enumeration_main()
    finally:
        sys.argv = original_argv

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Run user enumeration with config file')
    parser.add_argument('--use-config', action='store_true', 
                       help='Use config.py file instead of command line arguments')
    
    args, unknown = parser.parse_known_args()
    
    if args.use_config:
        asyncio.run(run_enumeration_with_config())
    else:
        # Run with command line arguments
        asyncio.run(enumeration_main())