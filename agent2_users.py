#!/usr/bin/env python3
"""
Microsoft Graph API User Enumeration Script
Handles large organizations (10,000+ users) with pagination, parallel processing, and real-time progress.
"""

import asyncio
import aiohttp
import json
import time
import sys
from typing import List, Dict, Optional, AsyncGenerator
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
import argparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('user_enumeration.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class UserInfo:
    """Data class for user information"""
    id: str
    mail: Optional[str]
    userPrincipalName: str
    displayName: str
    accountEnabled: bool
    createdDateTime: Optional[str]
    department: Optional[str]
    jobTitle: Optional[str]
    userType: Optional[str]


class GraphAPIClient:
    """Microsoft Graph API client with authentication and pagination support"""
    
    def __init__(self, client_id: str, client_secret: str, tenant_id: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.tenant_id = tenant_id
        self.access_token = None
        self.token_expires_at = 0
        self.base_url = "https://graph.microsoft.com/v1.0"
        self.auth_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
        
    async def get_access_token(self, session: aiohttp.ClientSession) -> str:
        """Get or refresh access token"""
        current_time = time.time()
        
        if self.access_token and current_time < self.token_expires_at:
            return self.access_token
            
        logger.info("Acquiring new access token...")
        
        data = {
            'client_id': self.client_id,
            'scope': 'https://graph.microsoft.com/.default',
            'client_secret': self.client_secret,
            'grant_type': 'client_credentials'
        }
        
        async with session.post(self.auth_url, data=data) as response:
            if response.status != 200:
                error_text = await response.text()
                raise Exception(f"Authentication failed: {response.status} - {error_text}")
                
            token_data = await response.json()
            self.access_token = token_data['access_token']
            # Set expiration time with 5-minute buffer
            self.token_expires_at = current_time + token_data.get('expires_in', 3600) - 300
            
        logger.info("Access token acquired successfully")
        return self.access_token
    
    async def make_request(self, session: aiohttp.ClientSession, url: str, params: Dict = None) -> Dict:
        """Make authenticated request to Graph API"""
        token = await self.get_access_token(session)
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        async with session.get(url, headers=headers, params=params) as response:
            if response.status == 429:  # Rate limited
                retry_after = int(response.headers.get('Retry-After', 60))
                logger.warning(f"Rate limited. Waiting {retry_after} seconds...")
                await asyncio.sleep(retry_after)
                return await self.make_request(session, url, params)
            elif response.status != 200:
                error_text = await response.text()
                raise Exception(f"API request failed: {response.status} - {error_text}")
                
            return await response.json()


class UserEnumerator:
    """Main class for enumerating users with parallel processing"""
    
    def __init__(self, graph_client: GraphAPIClient, max_concurrent: int = 10, page_size: int = 999):
        self.graph_client = graph_client
        self.max_concurrent = max_concurrent
        self.page_size = page_size
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.total_users = 0
        self.processed_users = 0
        self.start_time = None
        
    def print_progress(self, current: int, total: int, prefix: str = "Progress"):
        """Print real-time progress bar"""
        if total == 0:
            percentage = 0
        else:
            percentage = (current / total) * 100
            
        bar_length = 50
        filled_length = int(bar_length * current // total) if total > 0 else 0
        bar = '=' * filled_length + '-' * (bar_length - filled_length)
        
        elapsed_time = time.time() - self.start_time if self.start_time else 0
        rate = current / elapsed_time if elapsed_time > 0 else 0
        eta = (total - current) / rate if rate > 0 else 0
        
        sys.stdout.write(f'\r{prefix}: |{bar}| {current}/{total} ({percentage:.1f}%) '
                        f'Rate: {rate:.1f}/s ETA: {eta:.0f}s')
        sys.stdout.flush()
    
    async def get_user_count(self, session: aiohttp.ClientSession) -> int:
        """Get total user count for progress tracking"""
        url = f"{self.graph_client.base_url}/users/$count"
        params = {'$filter': 'accountEnabled eq true'}
        
        try:
            response_data = await self.graph_client.make_request(session, url, params)
            if isinstance(response_data, int):
                return response_data
            else:
                # Fallback: get first page and estimate
                logger.warning("Could not get exact user count, estimating...")
                url = f"{self.graph_client.base_url}/users"
                params = {
                    '$select': 'id',
                    '$filter': 'accountEnabled eq true',
                    '$top': 1
                }
                response_data = await self.graph_client.make_request(session, url, params)
                # Return a large estimate
                return 50000
        except Exception as e:
            logger.warning(f"Could not get user count: {e}")
            return 50000  # Default estimate
    
    async def fetch_users_page(self, session: aiohttp.ClientSession, url: str = None, 
                              params: Dict = None) -> AsyncGenerator[List[UserInfo], None]:
        """Fetch a single page of users"""
        async with self.semaphore:
            if url is None:
                url = f"{self.graph_client.base_url}/users"
                
            if params is None:
                params = {
                    '$select': 'id,mail,userPrincipalName,displayName,accountEnabled,createdDateTime,department,jobTitle,userType',
                    '$filter': 'accountEnabled eq true',
                    '$top': self.page_size
                }
            
            try:
                response_data = await self.graph_client.make_request(session, url, params)
                users_data = response_data.get('value', [])
                
                users = []
                for user_data in users_data:
                    try:
                        user = UserInfo(
                            id=user_data.get('id', ''),
                            mail=user_data.get('mail'),
                            userPrincipalName=user_data.get('userPrincipalName', ''),
                            displayName=user_data.get('displayName', ''),
                            accountEnabled=user_data.get('accountEnabled', False),
                            createdDateTime=user_data.get('createdDateTime'),
                            department=user_data.get('department'),
                            jobTitle=user_data.get('jobTitle'),
                            userType=user_data.get('userType')
                        )
                        users.append(user)
                    except Exception as e:
                        logger.warning(f"Error parsing user data: {e}")
                        continue
                
                self.processed_users += len(users)
                self.print_progress(self.processed_users, self.total_users, "Fetching users")
                
                yield users
                
                # Check for next page
                next_link = response_data.get('@odata.nextLink')
                if next_link:
                    async for next_page_users in self.fetch_users_page(session, next_link):
                        yield next_page_users
                        
            except Exception as e:
                logger.error(f"Error fetching users page: {e}")
                raise
    
    async def enumerate_all_users(self) -> List[UserInfo]:
        """Enumerate all users with parallel processing"""
        logger.info("Starting user enumeration...")
        self.start_time = time.time()
        all_users = []
        
        connector = aiohttp.TCPConnector(limit=self.max_concurrent * 2)
        timeout = aiohttp.ClientTimeout(total=300)  # 5 minute timeout
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            # Get total user count for progress tracking
            logger.info("Getting total user count...")
            self.total_users = await self.get_user_count(session)
            logger.info(f"Estimated total users: {self.total_users:,}")
            
            # Fetch all users with pagination
            async for users_batch in self.fetch_users_page(session):
                all_users.extend(users_batch)
                
                # Update progress
                if len(all_users) % 1000 == 0:
                    logger.info(f"Processed {len(all_users):,} users so far...")
        
        print()  # New line after progress bar
        elapsed_time = time.time() - self.start_time
        logger.info(f"User enumeration completed in {elapsed_time:.2f} seconds")
        logger.info(f"Total users enumerated: {len(all_users):,}")
        
        return all_users
    
    def filter_active_users(self, users: List[UserInfo]) -> List[UserInfo]:
        """Filter to only active users"""
        logger.info("Filtering active users...")
        active_users = [user for user in users if user.accountEnabled]
        logger.info(f"Active users: {len(active_users):,} out of {len(users):,}")
        return active_users
    
    def save_users_to_json(self, users: List[UserInfo], filename: str = "users_database.json"):
        """Save users to JSON file"""
        logger.info(f"Saving {len(users):,} users to {filename}...")
        
        # Convert to dictionaries for JSON serialization
        users_data = {
            "metadata": {
                "total_users": len(users),
                "extraction_date": datetime.now().isoformat(),
                "script_version": "2.0",
                "filters_applied": ["accountEnabled eq true"]
            },
            "users": [asdict(user) for user in users]
        }
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(users_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Successfully saved users to {filename}")
            
            # Save summary file
            summary_filename = filename.replace('.json', '_summary.json')
            summary_data = {
                "total_users": len(users),
                "extraction_date": datetime.now().isoformat(),
                "user_types": {},
                "departments": {},
                "domains": {}
            }
            
            # Generate statistics
            for user in users:
                # User types
                user_type = user.userType or "Unknown"
                summary_data["user_types"][user_type] = summary_data["user_types"].get(user_type, 0) + 1
                
                # Departments
                department = user.department or "Unknown"
                summary_data["departments"][department] = summary_data["departments"].get(department, 0) + 1
                
                # Domains from userPrincipalName
                if user.userPrincipalName and '@' in user.userPrincipalName:
                    domain = user.userPrincipalName.split('@')[-1]
                    summary_data["domains"][domain] = summary_data["domains"].get(domain, 0) + 1
            
            with open(summary_filename, 'w', encoding='utf-8') as f:
                json.dump(summary_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Summary saved to {summary_filename}")
            
        except Exception as e:
            logger.error(f"Error saving users to file: {e}")
            raise


async def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Microsoft Graph API User Enumeration')
    parser.add_argument('--client-id', required=True, help='Azure AD Application Client ID')
    parser.add_argument('--client-secret', required=True, help='Azure AD Application Client Secret')
    parser.add_argument('--tenant-id', required=True, help='Azure AD Tenant ID')
    parser.add_argument('--output', default='users_database.json', help='Output JSON file')
    parser.add_argument('--max-concurrent', type=int, default=10, help='Maximum concurrent requests')
    parser.add_argument('--page-size', type=int, default=999, help='Page size for API requests')
    parser.add_argument('--active-only', action='store_true', help='Filter active users only', default=True)
    
    args = parser.parse_args()
    
    try:
        # Initialize Graph API client
        logger.info("Initializing Microsoft Graph API client...")
        graph_client = GraphAPIClient(
            client_id=args.client_id,
            client_secret=args.client_secret,
            tenant_id=args.tenant_id
        )
        
        # Initialize user enumerator
        enumerator = UserEnumerator(
            graph_client=graph_client,
            max_concurrent=args.max_concurrent,
            page_size=args.page_size
        )
        
        # Enumerate all users
        logger.info("Starting user enumeration process...")
        all_users = await enumerator.enumerate_all_users()
        
        if not all_users:
            logger.warning("No users found!")
            return
        
        # Filter active users if requested
        if args.active_only:
            active_users = enumerator.filter_active_users(all_users)
            users_to_save = active_users
        else:
            users_to_save = all_users
        
        # Save to JSON file
        enumerator.save_users_to_json(users_to_save, args.output)
        
        # Print final statistics
        logger.info("=" * 60)
        logger.info("USER ENUMERATION COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Total users found: {len(all_users):,}")
        if args.active_only:
            logger.info(f"Active users: {len(users_to_save):,}")
        logger.info(f"Output file: {args.output}")
        logger.info(f"Log file: user_enumeration.log")
        
        # Display sample users
        if users_to_save:
            logger.info("\nSample users:")
            for i, user in enumerate(users_to_save[:5]):
                logger.info(f"  {i+1}. {user.displayName} ({user.userPrincipalName})")
        
    except Exception as e:
        logger.error(f"Error during user enumeration: {e}")
        raise


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())