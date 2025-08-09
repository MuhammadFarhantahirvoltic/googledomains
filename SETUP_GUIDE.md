# Enterprise Setup Guide for Google Workspace Domain Extraction

## System for 100+ Global Admins & 1,000,000+ Users

### Prerequisites

1. **Google Cloud Setup**
   ```bash
   # 1. Go to https://console.cloud.google.com
   # 2. Create a new project or select existing
   # 3. Enable these APIs:
   #    - Admin SDK API
   #    - Admin Reports API
   #    - Admin Directory API
   
   # 4. Create Service Account (RECOMMENDED for enterprise):
   #    - IAM & Admin > Service Accounts > Create
   #    - Grant roles: "Logs Viewer", "Admin SDK API Admin"
   #    - Create key (JSON format)
   ```

2. **Domain-Wide Delegation (for Service Account)**
   ```bash
   # 1. In Google Admin Console (admin.google.com)
   # 2. Security > API Controls > Domain-wide Delegation
   # 3. Add new client:
   #    - Client ID: (from service account)
   #    - Scopes:
   #      https://www.googleapis.com/auth/admin.reports.audit.readonly
   #      https://www.googleapis.com/auth/admin.directory.user.readonly
   ```

3. **System Requirements**
   - Python 3.8+
   - 8GB+ RAM (for processing large datasets)
   - 50GB+ free disk space
   - Stable internet connection
   - Linux/Mac recommended for production

### Installation

1. **Clone and Setup**
   ```bash
   # Install dependencies
   pip install -r requirements.txt
   
   # For better performance
   pip install ujson orjson  # Faster JSON parsing
   ```

2. **Configure Credentials**
   
   **Option A: OAuth (for testing)**
   ```bash
   # Place credentials.json in the script directory
   # Run once to authenticate:
   python extract_email_domains_enterprise.py
   ```
   
   **Option B: Service Account (RECOMMENDED for production)**
   ```python
   # Modify the authenticate function in the script:
   from google.oauth2 import service_account
   
   def authenticate_google_account():
       credentials = service_account.Credentials.from_service_account_file(
           'service-account-key.json',
           scopes=SCOPES
       )
       # Impersonate a super admin
       delegated_credentials = credentials.with_subject('admin@yourdomain.com')
       return delegated_credentials
   ```

### Running the Script

#### First Run (Full Historical Data)
```bash
# Interactive mode
python extract_email_domains_enterprise.py

# Enter when prompted:
# - Days to look back: 365 (or more for full history)
# - Domain: yourdomain.com
# - Process mode: A (for all users)
```

#### Automated Daily Runs
```bash
# Create a wrapper script for automation
cat > daily_extraction.sh << 'EOF'
#!/bin/bash
cd /path/to/googledomains
echo -e "1\nyourdomain.com\nA" | python extract_email_domains_enterprise.py
EOF

chmod +x daily_extraction.sh

# Add to crontab
crontab -e
# Add: 0 2 * * * /path/to/daily_extraction.sh
```

### Performance Optimization

1. **For 1M+ Users - Split Processing**
   ```bash
   # Create admin groups file
   cat > admin_groups.txt << 'EOF'
   admin1@domain.com
   admin2@domain.com
   admin3@domain.com
   # ... list all 100+ admins
   EOF
   
   # Run with specific admins (faster)
   python extract_email_domains_enterprise.py
   # Choose: S (specific admins)
   # Enter: admin_groups.txt
   ```

2. **Parallel Execution (Multiple Machines)**
   ```bash
   # Split user list into chunks
   # Machine 1: users 1-250,000
   # Machine 2: users 250,001-500,000
   # etc.
   
   # Merge results later:
   python merge_domain_results.py
   ```

3. **API Quota Management**
   - Default quota: 2,500 queries/100 seconds
   - Script auto-handles rate limits
   - For higher quotas: Request increase in Google Cloud Console

### Monitoring

1. **Check Progress**
   ```bash
   # View real-time logs
   tail -f enterprise_extraction.log
   
   # Check checkpoint
   cat checkpoint.json
   ```

2. **System Resources**
   ```bash
   # Monitor CPU/Memory
   htop
   
   # Monitor disk I/O
   iotop
   ```

### Resume After Interruption

The script automatically saves progress:
```bash
# Just run again - it will resume from last checkpoint
python extract_email_domains_enterprise.py
```

### Output Files

1. **Main Results**
   - `all_sent_domains.csv` - Domains your users send to
   - `all_received_domains.csv` - Domains sending to your users
   
2. **Progress Files**
   - `checkpoint.json` - Current progress (for resume)
   - `enterprise_extraction.log` - Detailed logs

3. **File Format**
   ```csv
   domain,first_seen,last_seen,total_count
   example.com,2024-01-01 10:00:00,2024-01-15 14:30:00,15420
   ```

### Troubleshooting

1. **Rate Limit Errors**
   - Script auto-retries with exponential backoff
   - Adjust `API_QUOTA_DELAY` in CONFIG if needed

2. **Memory Issues**
   - Reduce `MAX_DOMAINS_IN_MEMORY` in CONFIG
   - Process fewer users per batch

3. **Timeout Errors**
   - Check internet connection
   - Reduce `BATCH_SIZE` in CONFIG

4. **Permission Errors**
   ```bash
   # Ensure admin has these roles in Google Admin:
   - Super Admin OR
   - Custom role with:
     * Reports Admin
     * User Management Admin
   ```

### Best Practices

1. **Initial Full Scan**
   - Run during off-hours
   - Expect 24-48 hours for 1M users
   - Use dedicated machine/VM

2. **Daily Updates**
   - Schedule at 2-4 AM
   - Process only last 24 hours
   - Takes 1-2 hours typically

3. **Data Management**
   - Archive old CSV files monthly
   - Compress: `gzip all_*_domains_202401.csv`
   - Keep recent 3 months uncompressed

### Enterprise Deployment

For production deployment with 1M+ users:

```bash
# 1. Use dedicated VM/Server
#    - 16 CPU cores
#    - 32GB RAM
#    - SSD storage

# 2. Setup as systemd service
sudo cat > /etc/systemd/system/domain-extraction.service << 'EOF'
[Unit]
Description=Google Workspace Domain Extraction
After=network.target

[Service]
Type=simple
User=extractor
WorkingDirectory=/opt/domain-extraction
ExecStart=/usr/bin/python3 /opt/domain-extraction/extract_email_domains_enterprise.py
Restart=on-failure
RestartSec=300

[Install]
WantedBy=multi-user.target
EOF

# 3. Enable service
sudo systemctl enable domain-extraction
sudo systemctl start domain-extraction
```

### Security Notes

1. **Protect Credentials**
   ```bash
   chmod 600 credentials.json
   chmod 600 service-account-key.json
   ```

2. **Audit Logs**
   - All API access is logged in Google Workspace audit logs
   - Review regularly for compliance

3. **Data Privacy**
   - Script only extracts domains, not email content
   - Ensure CSV files are properly secured
   - Follow your organization's data retention policies