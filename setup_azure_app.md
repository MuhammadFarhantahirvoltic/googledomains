# Azure App Registration Setup for Organization-Wide Email Domain Extraction

## Required Steps to Extract Domains from All Users

Since direct password authentication has limitations, you need to create an Azure App Registration with proper permissions.

## Step-by-Step Setup

### 1. Create App Registration in Azure Portal

1. Go to [Azure Portal](https://portal.azure.com)
2. Sign in with: `awais@wowoutreachbloom.com`
3. Navigate to: **Azure Active Directory** > **App registrations**
4. Click: **New registration**
5. Enter:
   - Name: `Email Domain Extractor`
   - Supported account types: `Single tenant`
   - Redirect URI: Leave blank for now
6. Click **Register**

### 2. Save Application Details

After registration, note down:
- **Application (client) ID**: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`
- **Directory (tenant) ID**: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`

### 3. Create Client Secret

1. Go to: **Certificates & secrets**
2. Click: **New client secret**
3. Description: `Domain extraction secret`
4. Expires: Choose `24 months`
5. Click **Add**
6. **IMPORTANT**: Copy the secret value immediately (shown only once!)

### 4. Grant API Permissions (CRITICAL)

1. Go to: **API permissions**
2. Click: **Add a permission**
3. Choose: **Microsoft Graph**
4. Select: **Application permissions** (NOT Delegated)
5. Add these permissions:
   ```
   Mail.Read                  ✓ (Read mail in all mailboxes)
   Mail.ReadBasic.All        ✓ (Read basic mail in all mailboxes)
   User.Read.All             ✓ (Read all users' profiles)
   ```
6. **IMPORTANT**: Click **Grant admin consent for [Your Organization]**
   - A green checkmark ✓ should appear next to each permission

### 5. Create Configuration File

Create `azure_app_config.json`:
```json
{
    "tenant_id": "YOUR_TENANT_ID",
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET"
}
```

## Alternative: Use Exchange Online PowerShell

If app registration is not possible, use PowerShell as admin:

```powershell
# Install module
Install-Module -Name ExchangeOnlineManagement

# Connect
$password = ConvertTo-SecureString "70izJm7-zLWD" -AsPlainText -Force
$credential = New-Object System.Management.Automation.PSCredential("awais@wowoutreachbloom.com", $password)
Connect-ExchangeOnline -Credential $credential

# Get all mailboxes
$mailboxes = Get-Mailbox -ResultSize Unlimited

# Export message trace for all users
$startDate = (Get-Date).AddDays(-90)
$endDate = Get-Date

# Get messages (limited to 5000 per call)
$messages = Get-MessageTrace -StartDate $startDate -EndDate $endDate -PageSize 5000

# Export to CSV
$messages | Select-Object SenderAddress, RecipientAddress, Subject, Received | Export-Csv "all_messages.csv" -NoTypeInformation

# For historical data (older than 90 days)
Start-HistoricalSearch -ReportTitle "Domain Extraction" -StartDate (Get-Date).AddDays(-365) -EndDate (Get-Date).AddDays(-91) -ReportType MessageTrace -RecipientAddress * -NotifyAddress awais@wowoutreachbloom.com
```

## Limitations

### Without App Registration:
- Can only access your own mailbox
- Cannot access other users' emails programmatically
- Limited to manual exports

### With App Registration:
- Full access to all mailboxes
- Automated extraction
- Can process thousands of users
- Scheduled/recurring extraction possible

## Next Steps

1. Complete the Azure App Registration
2. Run the extraction script with app credentials
3. Or use PowerShell for immediate results

## Support

If you encounter issues:
1. Ensure you have Global Admin or Exchange Admin role
2. Verify all permissions are granted with admin consent
3. Check if your organization allows app-only authentication
4. Consider using Exchange Online PowerShell as fallback