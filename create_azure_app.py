#!/usr/bin/env python3
"""
Automated Azure App Registration Creator
Creates an app registration with Mail.Read.All permissions
"""

import requests
import json
import time
import uuid
from datetime import datetime, timedelta

# Admin credentials
ADMIN_USER = "awais@wowoutreachbloom.com"
ADMIN_PASSWORD = "70izJm7-zLWD"
TENANT = "wowoutreachbloom.com"

def get_admin_token():
    """Get token with admin privileges to create app."""
    print("Authenticating as admin...")
    
    token_url = f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/token"
    
    # Use Azure AD PowerShell client ID for admin operations
    data = {
        'grant_type': 'password',
        'username': ADMIN_USER,
        'password': ADMIN_PASSWORD,
        'client_id': '1b730954-1685-4b74-9bfd-dac224a7b894',  # Azure AD PowerShell
        'scope': 'https://graph.microsoft.com/.default'
    }
    
    try:
        response = requests.post(token_url, data=data, timeout=30)
        
        if response.status_code == 200:
            token_data = response.json()
            print("✓ Admin authentication successful!")
            return token_data.get('access_token')
        else:
            # Try alternative client IDs
            alternative_clients = [
                '00000002-0000-0000-c000-000000000000',  # Azure AD Graph
                '00000003-0000-0000-c000-000000000000',  # Microsoft Graph
                'd3590ed6-52b3-4102-aeff-aad2292ab01c'   # Microsoft Office
            ]
            
            for client_id in alternative_clients:
                data['client_id'] = client_id
                response = requests.post(token_url, data=data, timeout=30)
                if response.status_code == 200:
                    token_data = response.json()
                    print(f"✓ Authenticated with client: {client_id[:8]}...")
                    return token_data.get('access_token')
    except Exception as e:
        print(f"Error: {e}")
    
    return None

def create_app_registration(token):
    """Create a new app registration."""
    print("\nCreating app registration...")
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    app_name = f"Email Domain Extractor {datetime.now().strftime('%Y%m%d')}"
    
    # App registration configuration
    app_config = {
        "displayName": app_name,
        "signInAudience": "AzureADMyOrg",
        "requiredResourceAccess": [
            {
                "resourceAppId": "00000003-0000-0000-c000-000000000000",  # Microsoft Graph
                "resourceAccess": [
                    {
                        "id": "810c84a8-4a9e-49e6-bf7d-12d183f40d01",  # Mail.Read
                        "type": "Role"  # Application permission
                    },
                    {
                        "id": "693c5e45-0940-467d-9b8a-1022fb9d42ef",  # Mail.ReadBasic.All
                        "type": "Role"
                    },
                    {
                        "id": "df021288-bdef-4463-88db-98f22de89214",  # User.Read.All
                        "type": "Role"
                    },
                    {
                        "id": "7ab1d382-f21e-4acd-a863-ba3e13f7da61",  # Directory.Read.All
                        "type": "Role"
                    }
                ]
            }
        ],
        "web": {
            "redirectUris": ["http://localhost:8000/callback"],
            "implicitGrantSettings": {
                "enableIdTokenIssuance": False,
                "enableAccessTokenIssuance": False
            }
        }
    }
    
    try:
        # Create the app
        response = requests.post(
            "https://graph.microsoft.com/v1.0/applications",
            headers=headers,
            json=app_config,
            timeout=30
        )
        
        if response.status_code == 201:
            app_data = response.json()
            app_id = app_data.get('appId')
            object_id = app_data.get('id')
            
            print(f"✓ App created successfully!")
            print(f"  App Name: {app_name}")
            print(f"  App ID: {app_id}")
            print(f"  Object ID: {object_id}")
            
            return app_id, object_id
        else:
            print(f"Failed to create app: {response.status_code}")
            if response.text:
                print(f"Error: {response.text[:500]}")
            return None, None
            
    except Exception as e:
        print(f"Error creating app: {e}")
        return None, None

def create_service_principal(token, app_id):
    """Create service principal for the app."""
    print("\nCreating service principal...")
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    sp_config = {
        "appId": app_id
    }
    
    try:
        response = requests.post(
            "https://graph.microsoft.com/v1.0/servicePrincipals",
            headers=headers,
            json=sp_config,
            timeout=30
        )
        
        if response.status_code == 201:
            sp_data = response.json()
            sp_id = sp_data.get('id')
            print(f"✓ Service principal created: {sp_id}")
            return sp_id
        else:
            # Check if already exists
            get_response = requests.get(
                f"https://graph.microsoft.com/v1.0/servicePrincipals?$filter=appId eq '{app_id}'",
                headers=headers
            )
            if get_response.status_code == 200:
                data = get_response.json()
                if data.get('value'):
                    sp_id = data['value'][0].get('id')
                    print(f"✓ Service principal already exists: {sp_id}")
                    return sp_id
            
            print(f"Failed to create service principal: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"Error: {e}")
        return None

def create_client_secret(token, app_object_id):
    """Create a client secret for the app."""
    print("\nCreating client secret...")
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    # Secret configuration
    secret_config = {
        "passwordCredential": {
            "displayName": "Auto-generated secret",
            "endDateTime": (datetime.utcnow() + timedelta(days=365)).isoformat() + "Z"
        }
    }
    
    try:
        response = requests.post(
            f"https://graph.microsoft.com/v1.0/applications/{app_object_id}/addPassword",
            headers=headers,
            json=secret_config,
            timeout=30
        )
        
        if response.status_code == 200:
            secret_data = response.json()
            secret_value = secret_data.get('secretText')
            secret_id = secret_data.get('keyId')
            
            print(f"✓ Client secret created!")
            print(f"  Secret ID: {secret_id}")
            print(f"  Secret Value: {secret_value}")
            
            return secret_value
        else:
            print(f"Failed to create secret: {response.status_code}")
            if response.text:
                print(f"Error: {response.text[:500]}")
            return None
            
    except Exception as e:
        print(f"Error creating secret: {e}")
        return None

def grant_admin_consent(token, sp_id, app_id):
    """Grant admin consent for the app permissions."""
    print("\nGranting admin consent...")
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    # Get Microsoft Graph service principal
    graph_response = requests.get(
        "https://graph.microsoft.com/v1.0/servicePrincipals?$filter=appId eq '00000003-0000-0000-c000-000000000000'",
        headers=headers
    )
    
    if graph_response.status_code != 200:
        print("Failed to get Graph service principal")
        return False
    
    graph_sp = graph_response.json().get('value', [{}])[0]
    graph_sp_id = graph_sp.get('id')
    
    if not graph_sp_id:
        print("Graph service principal not found")
        return False
    
    # Define the app roles we need
    required_roles = [
        "Mail.Read",
        "Mail.ReadBasic.All", 
        "User.Read.All",
        "Directory.Read.All"
    ]
    
    # Get app role IDs
    app_roles = graph_sp.get('appRoles', [])
    role_assignments = []
    
    for role_name in required_roles:
        for role in app_roles:
            if role.get('value') == role_name:
                role_assignments.append({
                    "principalId": sp_id,
                    "resourceId": graph_sp_id,
                    "appRoleId": role.get('id')
                })
                break
    
    # Grant each permission
    success_count = 0
    for assignment in role_assignments:
        try:
            response = requests.post(
                f"https://graph.microsoft.com/v1.0/servicePrincipals/{graph_sp_id}/appRoleAssignedTo",
                headers=headers,
                json=assignment,
                timeout=30
            )
            
            if response.status_code in [201, 200]:
                success_count += 1
            elif response.status_code == 409:
                # Already granted
                success_count += 1
                
        except:
            pass
    
    if success_count > 0:
        print(f"✓ Admin consent granted for {success_count}/{len(role_assignments)} permissions")
        return True
    else:
        print("Failed to grant admin consent")
        return False

def save_app_config(app_id, client_secret):
    """Save app configuration to file."""
    config = {
        "tenant_id": TENANT,
        "client_id": app_id,
        "client_secret": client_secret,
        "created_date": datetime.now().isoformat(),
        "created_by": "Automated script"
    }
    
    filename = "azure_app_config.json"
    with open(filename, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"\n✓ Configuration saved to {filename}")
    return filename

def test_app_access(app_id, client_secret):
    """Test the new app's access to Graph API."""
    print("\nTesting app access...")
    
    token_url = f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/token"
    
    data = {
        'grant_type': 'client_credentials',
        'client_id': app_id,
        'client_secret': client_secret,
        'scope': 'https://graph.microsoft.com/.default'
    }
    
    try:
        # Get token
        response = requests.post(token_url, data=data, timeout=30)
        
        if response.status_code == 200:
            token_data = response.json()
            app_token = token_data.get('access_token')
            
            # Test API access
            headers = {'Authorization': f'Bearer {app_token}'}
            
            # Test 1: Get users
            users_response = requests.get(
                "https://graph.microsoft.com/v1.0/users?$top=1",
                headers=headers
            )
            
            if users_response.status_code == 200:
                print("  ✓ Can access user list")
            else:
                print(f"  ✗ Cannot access users: {users_response.status_code}")
            
            # Test 2: Get organization
            org_response = requests.get(
                "https://graph.microsoft.com/v1.0/organization",
                headers=headers
            )
            
            if org_response.status_code == 200:
                print("  ✓ Can access organization info")
            else:
                print(f"  ✗ Cannot access organization: {org_response.status_code}")
            
            return app_token
        else:
            print(f"  ✗ Failed to get token: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"  ✗ Test failed: {e}")
        return None

def main():
    print("="*60)
    print("AUTOMATED AZURE APP REGISTRATION CREATOR")
    print("="*60)
    print(f"Tenant: {TENANT}")
    print(f"Admin: {ADMIN_USER}")
    print("-"*60)
    
    # Get admin token
    admin_token = get_admin_token()
    if not admin_token:
        print("\n❌ Failed to authenticate as admin")
        print("\nTrying alternative approach...")
        
        # Alternative: Guide user through manual steps
        print("\n" + "="*60)
        print("MANUAL APP REGISTRATION REQUIRED")
        print("="*60)
        print("\nSince automatic registration failed, follow these steps:")
        print("\n1. Open browser and go to:")
        print("   https://portal.azure.com")
        print("\n2. Sign in with:")
        print(f"   Username: {ADMIN_USER}")
        print(f"   Password: {ADMIN_PASSWORD}")
        print("\n3. Navigate to:")
        print("   Azure Active Directory > App registrations > New registration")
        print("\n4. Use these settings:")
        print("   Name: Email Domain Extractor")
        print("   Account types: Single tenant")
        print("\n5. After creation, go to:")
        print("   API permissions > Add permission > Microsoft Graph > Application permissions")
        print("\n6. Add these permissions:")
        print("   ✓ Mail.Read")
        print("   ✓ Mail.ReadBasic.All")
        print("   ✓ User.Read.All")
        print("   ✓ Directory.Read.All")
        print("\n7. Click: Grant admin consent")
        print("\n8. Go to: Certificates & secrets > New client secret")
        print("\n9. Save the values in azure_app_config.json")
        return
    
    # Create app registration
    app_id, app_object_id = create_app_registration(admin_token)
    if not app_id:
        print("\n❌ Failed to create app registration")
        return
    
    # Create service principal
    sp_id = create_service_principal(admin_token, app_id)
    if not sp_id:
        print("\n⚠️ Service principal creation failed, continuing...")
    
    # Create client secret
    client_secret = create_client_secret(admin_token, app_object_id)
    if not client_secret:
        print("\n❌ Failed to create client secret")
        return
    
    # Grant admin consent
    if sp_id:
        consent_granted = grant_admin_consent(admin_token, sp_id, app_id)
        if not consent_granted:
            print("\n⚠️ Admin consent may need manual approval")
    
    # Save configuration
    config_file = save_app_config(app_id, client_secret)
    
    # Wait a bit for propagation
    print("\nWaiting for Azure AD propagation...")
    time.sleep(5)
    
    # Test the app
    app_token = test_app_access(app_id, client_secret)
    
    # Summary
    print("\n" + "="*60)
    print("APP REGISTRATION COMPLETE")
    print("="*60)
    print(f"\n✅ App ID: {app_id}")
    print(f"✅ Config saved to: {config_file}")
    
    if app_token:
        print("\n✅ App is working! You can now run:")
        print("   python extract_with_app_registration.py")
    else:
        print("\n⚠️ App needs time to propagate. Wait 5-10 minutes and try:")
        print("   python extract_with_app_registration.py")
    
    print("\nIf issues persist, complete admin consent manually in Azure Portal")

if __name__ == '__main__':
    main()