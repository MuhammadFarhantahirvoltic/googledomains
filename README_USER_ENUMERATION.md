# Microsoft Graph API User Enumeration Script

A comprehensive Python script for enumerating ALL users from Microsoft Graph API with support for large organizations (10,000+ users), parallel processing, pagination, and real-time progress tracking.

## Features

- **Complete User Enumeration**: Fetches ALL users with proper pagination
- **Large Organization Support**: Handles 10,000+ users efficiently
- **Parallel Processing**: Concurrent API requests for maximum speed
- **Real-time Progress**: Live progress bar with ETA and rate information
- **Active User Filtering**: Option to filter only active/enabled accounts
- **Comprehensive Data**: Extracts id, mail, userPrincipalName, displayName, and more
- **JSON Export**: Saves data to structured JSON file with metadata
- **Error Handling**: Robust error handling and retry logic
- **Rate Limit Management**: Automatic rate limit detection and backoff
- **Authentication**: Secure OAuth2 client credentials flow

## Prerequisites

### Azure AD Application Setup

1. **Register an Application**:
   - Go to Azure Portal → Azure Active Directory → App registrations
   - Click "New registration"
   - Name: "User Enumeration Script"
   - Supported account types: "Accounts in this organizational directory only"

2. **Configure API Permissions**:
   - Go to API permissions
   - Add permission → Microsoft Graph → Application permissions
   - Select: `User.Read.All`
   - Click "Grant admin consent for [your organization]"

3. **Create Client Secret**:
   - Go to Certificates & secrets
   - Click "New client secret"
   - Copy the secret value (you won't see it again!)

4. **Get Required IDs**:
   - Application (client) ID from the Overview page
   - Directory (tenant) ID from the Overview page
   - Client secret value from step 3

## Installation

1. **Clone or download the script files**:
   ```bash
   # The main files you need:
   # - agent2_users.py (main script)
   # - config_example.py (configuration template)
   # - requirements.txt (dependencies)
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up configuration**:
   ```bash
   cp config_example.py config.py
   # Edit config.py with your Azure AD details
   ```

## Usage

### Method 1: Command Line Arguments

```bash
python agent2_users.py \
  --client-id "your-client-id-here" \
  --client-secret "your-client-secret-here" \
  --tenant-id "your-tenant-id-here" \
  --output "users_database.json" \
  --max-concurrent 10 \
  --page-size 999 \
  --active-only
```

### Method 2: Configuration File

```bash
# Edit config.py first
python run_user_enumeration.py --use-config
```

### Command Line Options

- `--client-id`: Azure AD Application Client ID (required)
- `--client-secret`: Azure AD Application Client Secret (required)
- `--tenant-id`: Azure AD Tenant ID (required)
- `--output`: Output JSON file path (default: users_database.json)
- `--max-concurrent`: Maximum concurrent requests (default: 10)
- `--page-size`: Page size for API requests (default: 999, max: 999)
- `--active-only`: Filter to active users only (default: true)

## Output

The script generates several files:

### 1. users_database.json
Complete user data with metadata:
```json
{
  "metadata": {
    "total_users": 15234,
    "extraction_date": "2024-01-15T10:30:45",
    "script_version": "2.0",
    "filters_applied": ["accountEnabled eq true"]
  },
  "users": [
    {
      "id": "12345678-1234-1234-1234-123456789abc",
      "mail": "john.doe@company.com",
      "userPrincipalName": "john.doe@company.com",
      "displayName": "John Doe",
      "accountEnabled": true,
      "createdDateTime": "2023-01-15T09:00:00Z",
      "department": "Engineering",
      "jobTitle": "Software Engineer",
      "userType": "Member"
    }
  ]
}
```

### 2. users_database_summary.json
Statistical summary:
```json
{
  "total_users": 15234,
  "extraction_date": "2024-01-15T10:30:45",
  "user_types": {
    "Member": 14500,
    "Guest": 734
  },
  "departments": {
    "Engineering": 3500,
    "Sales": 2800,
    "Marketing": 1200
  },
  "domains": {
    "company.com": 14500,
    "partner.com": 734
  }
}
```

### 3. user_enumeration.log
Detailed execution log with timestamps and progress information.

## Performance

### Benchmarks
- **Small org (1,000 users)**: ~30-60 seconds
- **Medium org (10,000 users)**: ~5-10 minutes
- **Large org (50,000+ users)**: ~20-45 minutes

### Optimization Tips

1. **Concurrent Requests**: Increase `--max-concurrent` for faster processing (but watch rate limits)
2. **Page Size**: Use maximum page size (999) for fewer API calls
3. **Network**: Use a fast, stable internet connection
4. **Filtering**: Use `--active-only` to reduce processing time

## Rate Limiting

The script automatically handles Microsoft Graph rate limits:
- Detects 429 (Too Many Requests) responses
- Implements exponential backoff
- Respects `Retry-After` headers
- Manages token expiration and refresh

## Error Handling

Comprehensive error handling for:
- Authentication failures
- Network connectivity issues
- API rate limiting
- Invalid responses
- Token expiration
- Timeout handling

## Security Considerations

1. **Client Secret**: Store securely, never commit to version control
2. **Permissions**: Use least-privilege principle (User.Read.All only)
3. **Logs**: Review logs for sensitive information before sharing
4. **Output Files**: Secure storage of user data files
5. **Network**: Use secure connections and trusted networks

## Troubleshooting

### Common Issues

1. **"Authentication failed"**:
   - Verify client ID, secret, and tenant ID
   - Ensure client secret hasn't expired
   - Check API permissions are granted with admin consent

2. **"Insufficient privileges"**:
   - Verify User.Read.All permission is granted
   - Ensure admin consent was provided

3. **Rate limiting issues**:
   - Reduce `--max-concurrent` value
   - The script handles this automatically with backoff

4. **Empty results**:
   - Check if organization has users
   - Verify filters aren't too restrictive
   - Check application permissions

### Debug Mode

Enable verbose logging:
```python
# In the script, change logging level
logging.basicConfig(level=logging.DEBUG)
```

## Script Architecture

### Key Components

1. **GraphAPIClient**: Handles authentication and API requests
2. **UserEnumerator**: Manages pagination and parallel processing  
3. **UserInfo**: Data class for user information
4. **Progress Tracking**: Real-time progress bar and statistics

### Flow
1. Authenticate with Azure AD
2. Get total user count (for progress tracking)
3. Fetch users in parallel batches with pagination
4. Filter and process user data
5. Save to JSON with metadata and summary

## Customization

### Adding More User Fields

Edit the `UserInfo` dataclass and API select query:

```python
@dataclass
class UserInfo:
    # Add new fields
    mobilePhone: Optional[str]
    officeLocation: Optional[str]
    
# Update the select query
'$select': 'id,mail,userPrincipalName,displayName,accountEnabled,mobilePhone,officeLocation'
```

### Custom Filtering

Modify the filter parameter:
```python
# Example: Only users from specific domain
'$filter': 'accountEnabled eq true and endswith(mail, \'@company.com\')'
```

## License

This script is provided as-is for educational and administrative purposes. Use responsibly and in compliance with your organization's policies.

## Support

For issues or questions:
1. Check the log files for detailed error information
2. Verify Azure AD application setup and permissions
3. Test with a smaller scope first (single user query)
4. Review Microsoft Graph API documentation for rate limits and permissions