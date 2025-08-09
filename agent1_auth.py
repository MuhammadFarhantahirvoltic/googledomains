#!/usr/bin/env python3
"""
Azure Authentication Handler for Microsoft Graph API

This module provides robust authentication handling for Microsoft Graph API access,
including token acquisition, refresh, validation, and comprehensive error handling.
"""

import json
import time
import logging
import requests
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
import os
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AzureAuthenticationError(Exception):
    """Custom exception for Azure authentication errors"""
    pass

class TokenExpiredError(AzureAuthenticationError):
    """Raised when token has expired and refresh failed"""
    pass

class ConfigurationError(AzureAuthenticationError):
    """Raised when configuration is invalid or missing"""
    pass

class AzureAuthHandler:
    """Handles Azure authentication for Microsoft Graph API"""
    
    def __init__(self, config_file: str = None):
        """
        Initialize the authentication handler
        
        Args:
            config_file: Path to azure_app_config.json file
        """
        self.config_file = config_file or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), 
            'azure_app_config.json'
        )
        self.config = self._load_config()
        self.token_cache = {}
        self.token_file = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), 
            '.azure_token_cache.json'
        )
        self._load_cached_token()
        
        # Graph API endpoints for testing
        self.base_url = "https://graph.microsoft.com/v1.0"
        self.test_endpoints = {
            'users': f"{self.base_url}/users",
            'mailboxes': f"{self.base_url}/users"  # Will test user mailboxes via users endpoint
        }
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from azure_app_config.json"""
        try:
            if not os.path.exists(self.config_file):
                raise ConfigurationError(f"Configuration file not found: {self.config_file}")
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            required_fields = ['tenant_id', 'client_id', 'client_secret']
            missing_fields = [field for field in required_fields if not config.get(field)]
            
            if missing_fields:
                raise ConfigurationError(f"Missing required configuration fields: {missing_fields}")
            
            logger.info("Configuration loaded successfully")
            return config
            
        except json.JSONDecodeError as e:
            raise ConfigurationError(f"Invalid JSON in configuration file: {e}")
        except Exception as e:
            raise ConfigurationError(f"Error loading configuration: {e}")
    
    def _load_cached_token(self):
        """Load cached token from file if it exists"""
        try:
            if os.path.exists(self.token_file):
                with open(self.token_file, 'r') as f:
                    self.token_cache = json.load(f)
                logger.info("Cached token loaded")
        except Exception as e:
            logger.warning(f"Could not load cached token: {e}")
            self.token_cache = {}
    
    def _save_token_cache(self):
        """Save token to cache file"""
        try:
            with open(self.token_file, 'w') as f:
                json.dump(self.token_cache, f, indent=2)
            logger.info("Token cached successfully")
        except Exception as e:
            logger.warning(f"Could not save token cache: {e}")
    
    def _is_token_valid(self) -> bool:
        """Check if current token is valid and not expired"""
        if not self.token_cache.get('access_token'):
            return False
        
        expires_at = self.token_cache.get('expires_at')
        if not expires_at:
            return False
        
        # Add 5-minute buffer before expiration
        expiry_time = datetime.fromisoformat(expires_at) - timedelta(minutes=5)
        return datetime.now() < expiry_time
    
    def _acquire_token_with_retry(self, max_retries: int = 3, retry_delay: int = 2) -> Dict[str, Any]:
        """
        Acquire access token with retry logic
        
        Args:
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
            
        Returns:
            Dictionary containing token information
            
        Raises:
            AzureAuthenticationError: If token acquisition fails after retries
        """
        tenant_id = self.config['tenant_id']
        token_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
        
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'client_credentials',
            'client_id': self.config['client_id'],
            'client_secret': self.config['client_secret'],
            'scope': 'https://graph.microsoft.com/.default'
        }
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Acquiring token (attempt {attempt + 1}/{max_retries})")
                
                response = requests.post(
                    token_url, 
                    headers=headers, 
                    data=data, 
                    timeout=30
                )
                
                if response.status_code == 200:
                    token_data = response.json()
                    
                    # Calculate expiration time
                    expires_in = token_data.get('expires_in', 3600)
                    expires_at = datetime.now() + timedelta(seconds=expires_in)
                    
                    # Store token information
                    self.token_cache = {
                        'access_token': token_data['access_token'],
                        'token_type': token_data.get('token_type', 'Bearer'),
                        'expires_in': expires_in,
                        'expires_at': expires_at.isoformat(),
                        'scope': token_data.get('scope', 'https://graph.microsoft.com/.default'),
                        'acquired_at': datetime.now().isoformat()
                    }
                    
                    self._save_token_cache()
                    logger.info("Token acquired successfully")
                    return self.token_cache
                    
                else:
                    error_msg = f"Token acquisition failed: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    
                    if response.status_code in [400, 401, 403]:
                        # Don't retry for authentication/authorization errors
                        raise AzureAuthenticationError(error_msg)
                    
                    if attempt < max_retries - 1:
                        logger.info(f"Retrying in {retry_delay} seconds...")
                        time.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                    
            except requests.exceptions.RequestException as e:
                error_msg = f"Network error during token acquisition: {e}"
                logger.error(error_msg)
                
                if attempt < max_retries - 1:
                    logger.info(f"Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    raise AzureAuthenticationError(error_msg)
            
            except Exception as e:
                error_msg = f"Unexpected error during token acquisition: {e}"
                logger.error(error_msg)
                raise AzureAuthenticationError(error_msg)
        
        raise AzureAuthenticationError(f"Token acquisition failed after {max_retries} attempts")
    
    def get_valid_token(self, force_refresh: bool = False) -> str:
        """
        Get a valid access token, refreshing if necessary
        
        Args:
            force_refresh: Force token refresh even if current token is valid
            
        Returns:
            Valid access token string
            
        Raises:
            AzureAuthenticationError: If token acquisition/refresh fails
        """
        try:
            if force_refresh or not self._is_token_valid():
                logger.info("Acquiring new token...")
                self._acquire_token_with_retry()
            else:
                logger.info("Using cached valid token")
            
            return self.token_cache['access_token']
            
        except Exception as e:
            logger.error(f"Failed to get valid token: {e}")
            raise AzureAuthenticationError(f"Failed to get valid token: {e}")
    
    def get_auth_headers(self) -> Dict[str, str]:
        """
        Get authentication headers for API requests
        
        Returns:
            Dictionary containing Authorization header
        """
        token = self.get_valid_token()
        return {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
    
    def validate_token_access(self) -> Tuple[bool, str]:
        """
        Validate that the token works for Graph API access
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            headers = self.get_auth_headers()
            
            # Test basic Graph API access using users endpoint (works with app-only auth)
            response = requests.get(
                f"{self.base_url}/users?$top=1",
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info("Token validation successful - Graph API accessible")
                return True, "Token is valid and Graph API is accessible"
            elif response.status_code == 401:
                logger.error("Token validation failed - Unauthorized")
                return False, "Token is invalid or expired"
            elif response.status_code == 403:
                logger.error("Token validation failed - Forbidden")
                return False, "Token lacks required permissions"
            else:
                error_msg = f"Token validation failed: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return False, error_msg
                
        except Exception as e:
            error_msg = f"Error during token validation: {e}"
            logger.error(error_msg)
            return False, error_msg
    
    def test_endpoint_access(self, endpoint_name: str) -> Tuple[bool, str, Optional[Dict]]:
        """
        Test access to specific Graph API endpoints
        
        Args:
            endpoint_name: Name of endpoint to test ('users' or 'mailboxes')
            
        Returns:
            Tuple of (success: bool, message: str, data: Optional[Dict])
        """
        if endpoint_name not in self.test_endpoints:
            return False, f"Unknown endpoint: {endpoint_name}", None
        
        try:
            headers = self.get_auth_headers()
            
            logger.info(f"Testing access to {endpoint_name} endpoint...")
            
            if endpoint_name == 'mailboxes':
                # Test mailbox access by getting a user's mailFolders
                # First get a user, then test their mailbox
                users_response = requests.get(
                    f"{self.base_url}/users?$top=1",
                    headers=headers,
                    timeout=30
                )
                
                if users_response.status_code != 200:
                    error_msg = f"Cannot test mailboxes - users endpoint failed: {users_response.status_code}"
                    logger.error(error_msg)
                    return False, error_msg, None
                
                users_data = users_response.json()
                if not users_data.get('value'):
                    error_msg = "Cannot test mailboxes - no users found"
                    logger.error(error_msg)
                    return False, error_msg, None
                
                user_id = users_data['value'][0]['id']
                endpoint_url = f"{self.base_url}/users/{user_id}/mailFolders"
                
            else:
                endpoint_url = self.test_endpoints[endpoint_name]
            
            response = requests.get(
                endpoint_url,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                count = len(data.get('value', []))
                success_msg = f"{endpoint_name} endpoint accessible - found {count} items"
                logger.info(success_msg)
                return True, success_msg, data
            elif response.status_code == 401:
                error_msg = f"{endpoint_name} endpoint - Unauthorized (token invalid)"
                logger.error(error_msg)
                return False, error_msg, None
            elif response.status_code == 403:
                error_msg = f"{endpoint_name} endpoint - Forbidden (insufficient permissions)"
                logger.error(error_msg)
                return False, error_msg, None
            else:
                error_msg = f"{endpoint_name} endpoint error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return False, error_msg, None
                
        except Exception as e:
            error_msg = f"Error testing {endpoint_name} endpoint: {e}"
            logger.error(error_msg)
            return False, error_msg, None
    
    def test_all_endpoints(self) -> Dict[str, Dict[str, Any]]:
        """
        Test access to all configured endpoints
        
        Returns:
            Dictionary with test results for each endpoint
        """
        results = {}
        
        logger.info("Testing all endpoints...")
        
        for endpoint_name in self.test_endpoints.keys():
            success, message, data = self.test_endpoint_access(endpoint_name)
            results[endpoint_name] = {
                'success': success,
                'message': message,
                'data_preview': str(data)[:200] + "..." if data else None
            }
        
        return results
    
    def get_token_info(self) -> Dict[str, Any]:
        """
        Get information about the current token
        
        Returns:
            Dictionary containing token metadata
        """
        if not self.token_cache:
            return {'status': 'No token cached'}
        
        expires_at = self.token_cache.get('expires_at')
        if expires_at:
            expires_at_dt = datetime.fromisoformat(expires_at)
            time_until_expiry = expires_at_dt - datetime.now()
            expires_in_minutes = int(time_until_expiry.total_seconds() / 60)
        else:
            expires_in_minutes = None
        
        return {
            'status': 'Token cached',
            'token_type': self.token_cache.get('token_type'),
            'scope': self.token_cache.get('scope'),
            'acquired_at': self.token_cache.get('acquired_at'),
            'expires_at': expires_at,
            'expires_in_minutes': expires_in_minutes,
            'is_valid': self._is_token_valid()
        }

# Global instance for easy access
_auth_handler = None

def get_auth_handler() -> AzureAuthHandler:
    """Get or create the global authentication handler instance"""
    global _auth_handler
    if _auth_handler is None:
        _auth_handler = AzureAuthHandler()
    return _auth_handler

def get_valid_token(force_refresh: bool = False) -> str:
    """
    Get a valid access token (main exported function)
    
    Args:
        force_refresh: Force token refresh even if current token is valid
        
    Returns:
        Valid access token string
    """
    auth_handler = get_auth_handler()
    return auth_handler.get_valid_token(force_refresh)

def get_auth_headers() -> Dict[str, str]:
    """Get authentication headers for API requests"""
    auth_handler = get_auth_handler()
    return auth_handler.get_auth_headers()

def validate_access() -> bool:
    """Validate that authentication is working"""
    auth_handler = get_auth_handler()
    success, _ = auth_handler.validate_token_access()
    return success

def main():
    """Main function for testing the authentication handler"""
    try:
        print("=== Azure Authentication Handler Test ===\n")
        
        # Initialize handler
        auth_handler = AzureAuthHandler()
        
        # Show token info
        print("1. Token Information:")
        token_info = auth_handler.get_token_info()
        for key, value in token_info.items():
            print(f"   {key}: {value}")
        print()
        
        # Get valid token
        print("2. Acquiring Token:")
        token = auth_handler.get_valid_token()
        print(f"   Token acquired: {token[:20]}...{token[-20:] if len(token) > 40 else token}")
        print()
        
        # Validate token access
        print("3. Validating Token Access:")
        success, message = auth_handler.validate_token_access()
        print(f"   Status: {'✓' if success else '✗'} {message}")
        print()
        
        # Test endpoints
        print("4. Testing Endpoints:")
        results = auth_handler.test_all_endpoints()
        for endpoint, result in results.items():
            status_icon = '✓' if result['success'] else '✗'
            print(f"   {endpoint}: {status_icon} {result['message']}")
        print()
        
        # Updated token info
        print("5. Final Token Information:")
        final_token_info = auth_handler.get_token_info()
        for key, value in final_token_info.items():
            print(f"   {key}: {value}")
        
        print("\n=== Test Complete ===")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        print(f"❌ Test failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())

# Example usage:
"""
Example usage from another script:

from agent1_auth import get_valid_token, get_auth_headers
import requests

# Get a valid token
token = get_valid_token()
print(f"Token: {token[:20]}...")

# Get auth headers for API requests
headers = get_auth_headers()

# Make API request
response = requests.get(
    'https://graph.microsoft.com/v1.0/users',
    headers=headers
)

if response.status_code == 200:
    users = response.json()
    print(f"Found {len(users['value'])} users")
else:
    print(f"Error: {response.status_code} - {response.text}")
"""