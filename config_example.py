#!/usr/bin/env python3
"""
Configuration example for the Microsoft Graph API User Enumeration Script
Copy this file to config.py and fill in your Azure AD application details.
"""

# Azure AD Application Registration Details
# To get these values:
# 1. Go to Azure Portal -> Azure Active Directory -> App registrations
# 2. Create a new application or use existing one
# 3. Grant the following API permissions:
#    - Microsoft Graph -> Application permissions -> User.Read.All
# 4. Grant admin consent for your organization

AZURE_CONFIG = {
    "CLIENT_ID": "your-client-id-here",           # Application (client) ID
    "CLIENT_SECRET": "your-client-secret-here",   # Client secret value (not ID)
    "TENANT_ID": "your-tenant-id-here"            # Directory (tenant) ID
}

# Script Configuration
SCRIPT_CONFIG = {
    "MAX_CONCURRENT_REQUESTS": 10,    # Adjust based on your rate limits
    "PAGE_SIZE": 999,                 # Maximum page size (999 is Graph API limit)
    "OUTPUT_FILE": "users_database.json",
    "ACTIVE_USERS_ONLY": True,        # Filter to only active accounts
    "LOG_LEVEL": "INFO"               # DEBUG, INFO, WARNING, ERROR
}

# Required Azure AD API Permissions for this script:
# - User.Read.All (Application permission)
# - Directory.Read.All (Optional, for additional user properties)

# Example usage:
"""
python agent2_users.py --client-id "your-client-id" --client-secret "your-secret" --tenant-id "your-tenant-id"
"""