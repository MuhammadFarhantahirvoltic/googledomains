# Microsoft 365 Email Domain Extractor Setup Guide

## For Organizations with 100+ Admins & 1,000,000+ Users

### Overview
This tool extracts all email domains that your Microsoft 365 organization communicates with, similar to the Google Workspace version but using Microsoft Graph API.

## Prerequisites

### 1. Azure AD App Registration

1. **Go to Azure Portal**
   ```
   https://portal.azure.com
   ```

2. **Register New Application**
   - Navigate to: Azure Active Directory > App registrations > New registration
   - Name: "Email Domain Extractor"
   - Supported account types: "Single tenant"
   - Click Register

3. **Save Application Details**
   - Application (client) ID: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`
   - Directory (tenant) ID: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`

4. **Create Client Secret**
   - Go to: Certificates & secrets > New client secret
   - Description: "Email extractor secret"
   - Expires: 24 months
   - Copy the secret value immediately (shown only once!)

5. **Grant API Permissions**
   - Go to: API permissions > Add a permission
   - Choose: Microsoft Graph > Application permissions
   - Add these permissions:
     ```
     Mail.Read                    (Read mail in all mailboxes)
     Mail.ReadBasic              (Read basic mail properties)
     User.Read.All               (Read all users' profiles)
     AuditLog.Read.All          (Read audit logs - requires E5)
     Reports.Read.All           (Read all reports)
     ```
   - Click: Grant admin consent for [Your Organization]

### 2. License Requirements

- **Basic Operation**: Works with any Microsoft 365 license
- **Faster Processing**: E5 license enables audit log access
- **Alternative**: Use Exchange Online PowerShell for message tracking

## Installation

1. **Install Python Dependencies**
   ```bash
   cd /Users/muhammadfarhantahir/Documents/googledomains
   pip install -r requirements_m365.txt
   ```

2. **First Run - Interactive Setup**
   ```bash
   python extract_email_domains_microsoft365.py
   
   # You'll be prompted for:
   # - Tenant ID
   # - Client ID  
   # - Client Secret
   # These will be saved in m365_config.json
   ```

## Running the Script

### First Full Scan
```bash
python extract_email_domains_microsoft365.py

# Prompts:
# Organization domain: yourcompany.com
# Days to look back: 30 (or 365 for full history)
# Process mode: A (all users)
```

### For Large Organizations (1M+ Users)

1. **Create User Batch Files**
   ```bash
   # Split users by department or first letter
   cat > sales_users.txt << 'EOF'
   user1@company.com
   user2@company.com
   EOF
   
   # Run with specific users
   python extract_email_domains_microsoft365.py
   # Choose: S (specific users)
   # Enter: sales_users.txt
   ```

2. **Parallel Processing Setup**
   ```bash
   # Run multiple instances with different user groups
   # Terminal 1:
   python extract_email_domains_microsoft365.py  # Users A-M
   
   # Terminal 2:
   python extract_email_domains_microsoft365.py  # Users N-Z
   ```

## Performance Optimization

### API Limits
- **Microsoft Graph**: 
  - 10,000 requests per 10 minutes per app
  - Script handles throttling automatically

### Recommended Approach for 1M+ Users

1. **Use Message Trace (PowerShell Alternative)**
   ```powershell
   # More efficient for large scale
   Get-MessageTrace -StartDate (Get-Date).AddDays(-7) -EndDate (Get-Date) | 
   Select-Object SenderAddress, RecipientAddress
   ```

2. **Process in Batches**
   - Split by alphabet: A-D, E-H, etc.
   - Process 100,000 users per batch
   - Run overnight/weekends

3. **Use Multiple App Registrations**
   - Create 5-10 app registrations
   - Distribute load across apps
   - Avoid hitting single app limits

## Output Files

- `m365_sent_domains.csv` - Domains your users send to
- `m365_received_domains.csv` - Domains sending to your users
- `checkpoint_m365.json` - Progress tracking
- `m365_config.json` - Saved configuration

## Automated Daily Runs

### Windows Task Scheduler
```xml
<!-- Save as domain_extractor.xml -->
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2024-01-01T02:00:00</StartBoundary>
      <Repetition>
        <Interval>P1D</Interval>
      </Repetition>
    </CalendarTrigger>
  </Triggers>
  <Actions>
    <Exec>
      <Command>python</Command>
      <Arguments>C:\path\to\extract_email_domains_microsoft365.py</Arguments>
      <WorkingDirectory>C:\path\to\</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
```

### Linux/Mac Cron
```bash
# Add to crontab
0 2 * * * cd /path/to/script && python extract_email_domains_microsoft365.py < daily_inputs.txt
```

## Troubleshooting

### Common Issues

1. **"Insufficient privileges"**
   - Ensure admin consent granted
   - Check app has Mail.Read permission
   - Verify user running script has admin rights

2. **"Token acquisition failed"**
   - Check client secret hasn't expired
   - Verify tenant ID is correct
   - Ensure app registration is in same tenant

3. **Slow Performance**
   - Normal: 1-2 hours per 100,000 messages
   - Consider using Exchange PowerShell instead
   - Process users in smaller batches

4. **Memory Issues**
   ```python
   # Edit CONFIG in script:
   'MAX_DOMAINS_IN_MEMORY': 50000,  # Reduce from 100000
   'BATCH_SIZE': 500,  # Reduce from 999
   ```

## Alternative: Exchange Online PowerShell

For faster processing of 1M+ users:

```powershell
# Install Exchange Online module
Install-Module -Name ExchangeOnlineManagement

# Connect
Connect-ExchangeOnline -UserPrincipalName admin@company.com

# Export message trace (much faster)
$startDate = (Get-Date).AddDays(-7)
$endDate = Get-Date

Get-MessageTrace -StartDate $startDate -EndDate $endDate -PageSize 5000 |
Select-Object @{Name='SenderDomain';Expression={$_.SenderAddress.Split('@')[1]}},
              @{Name='RecipientDomain';Expression={$_.RecipientAddress.Split('@')[1]}} |
Export-Csv -Path "message_trace.csv" -NoTypeInformation
```

## Security Best Practices

1. **Protect Credentials**
   ```bash
   chmod 600 m365_config.json
   # Never commit to git
   echo "m365_config.json" >> .gitignore
   ```

2. **Use Certificate Instead of Secret**
   - More secure than client secrets
   - Upload certificate to app registration
   - Modify script to use certificate auth

3. **Audit Trail**
   - All API access logged in Azure AD
   - Review sign-in logs regularly
   - Set up alerts for unusual activity

## Support

- Check `microsoft365_extraction.log` for detailed errors
- Microsoft Graph Explorer for API testing: https://developer.microsoft.com/graph/graph-explorer
- Ensure your organization allows app-only access to Mail.Read