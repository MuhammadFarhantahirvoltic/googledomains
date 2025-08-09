#!/usr/bin/env python3
"""
Domain Aggregation and Analysis Script
=====================================

This script performs comprehensive domain analysis including:
1. Loading mailbox data from JSON or CSV files
2. Aggregating domains with counts
3. Categorizing domains by type
4. Calculating detailed statistics
5. Identifying top senders and receivers
6. Creating comprehensive domain analysis output
7. Efficient data structures for large datasets

Author: Agent 4 Domain Analysis
Date: 2025-08-09
"""

import json
import csv
import os
import re
from collections import defaultdict, Counter, OrderedDict
from datetime import datetime, timezone
from typing import Dict, List, Tuple, Set, Any, Optional, Union
import logging
from dataclasses import dataclass, asdict
from pathlib import Path
import heapq
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('domain_analysis.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class DomainStats:
    """Statistics for a single domain"""
    domain: str
    total_count: int
    sent_count: int
    received_count: int
    unique_senders: int
    unique_receivers: int
    category: str
    subcategory: str
    first_seen: Optional[str] = None
    last_seen: Optional[str] = None
    average_per_day: float = 0.0
    top_senders: List[str] = None
    top_receivers: List[str] = None
    
    def __post_init__(self):
        if self.top_senders is None:
            self.top_senders = []
        if self.top_receivers is None:
            self.top_receivers = []


class DomainCategorizer:
    """Categorizes domains into business types"""
    
    def __init__(self):
        self.categories = {
            'Email_Providers': {
                'patterns': [
                    r'gmail\.com$', r'yahoo\.com$', r'hotmail\.com$', r'outlook\.com$',
                    r'aol\.com$', r'mail\.com$', r'protonmail\.com$', r'icloud\.com$',
                    r'live\.com$', r'msn\.com$', r'ymail\.com$', r'rocketmail\.com$'
                ],
                'keywords': ['mail', 'email', 'webmail']
            },
            'Cloud_Services': {
                'patterns': [
                    r'amazonaws\.com$', r'googlecloud\.com$', r'azure\.com$', 
                    r'digitalocean\.com$', r'cloudflare\.com$', r'herokuapp\.com$',
                    r'vercel\.app$', r'netlify\.com$', r'firebase\.com$'
                ],
                'keywords': ['cloud', 'aws', 'azure', 'gcp', 'cdn', 'hosting']
            },
            'Microsoft_Services': {
                'patterns': [
                    r'microsoft\.com$', r'onmicrosoft\.com$', r'office365\.com$',
                    r'sharepoint\.com$', r'outlook\.office365\.com$', r'teams\.microsoft\.com$'
                ],
                'keywords': ['microsoft', 'office', 'sharepoint', 'teams', 'azure']
            },
            'Marketing_Outreach': {
                'patterns': [
                    r'outreach.*\.com$', r'.*outreach\.com$', r'.*bloom\.com$',
                    r'.*labs\.com$', r'.*direct\.com$', r'.*central\.com$',
                    r'dlvry.*\.com$', r'.*dlvry\.com$', r'.*recruiters\.com$'
                ],
                'keywords': ['outreach', 'marketing', 'campaign', 'blast', 'newsletter', 'promo']
            },
            'Government': {
                'patterns': [
                    r'\.gov$', r'\.mil$', r'\.state\..*\.us$', r'\.fed\.us$'
                ],
                'keywords': ['government', 'federal', 'state', 'municipal']
            },
            'Educational': {
                'patterns': [
                    r'\.edu$', r'\.ac\..*$', r'university\..*$', r'.*\.university\..*$',
                    r'college\..*$', r'.*\.college\..*$', r'school\..*$'
                ],
                'keywords': ['university', 'college', 'school', 'academic', 'education']
            },
            'Financial': {
                'patterns': [
                    r'.*bank.*\.com$', r'.*credit.*\.com$', r'.*financial.*\.com$',
                    r'.*investment.*\.com$', r'paypal\.com$', r'stripe\.com$'
                ],
                'keywords': ['bank', 'financial', 'credit', 'investment', 'payment', 'paypal', 'stripe']
            },
            'Social_Media': {
                'patterns': [
                    r'facebook\.com$', r'twitter\.com$', r'linkedin\.com$', r'instagram\.com$',
                    r'tiktok\.com$', r'snapchat\.com$', r'youtube\.com$', r'reddit\.com$'
                ],
                'keywords': ['social', 'facebook', 'twitter', 'linkedin', 'instagram']
            },
            'E_Commerce': {
                'patterns': [
                    r'amazon\.com$', r'ebay\.com$', r'shopify\.com$', r'etsy\.com$',
                    r'.*shop.*\.com$', r'.*store.*\.com$', r'.*commerce.*\.com$'
                ],
                'keywords': ['shop', 'store', 'commerce', 'retail', 'marketplace']
            },
            'Technology': {
                'patterns': [
                    r'github\.com$', r'stackoverflow\.com$', r'docker\.com$',
                    r'.*tech.*\.com$', r'.*dev.*\.com$', r'.*api.*\.com$'
                ],
                'keywords': ['tech', 'software', 'development', 'api', 'platform']
            },
            'News_Media': {
                'patterns': [
                    r'.*news.*\.com$', r'.*media.*\.com$', r'.*press.*\.com$',
                    r'.*times.*\.com$', r'.*post.*\.com$'
                ],
                'keywords': ['news', 'media', 'press', 'journalism', 'publication']
            }
        }
    
    def categorize_domain(self, domain: str) -> Tuple[str, str]:
        """Categorize a domain and return (category, subcategory)"""
        domain_lower = domain.lower()
        
        for category, rules in self.categories.items():
            # Check patterns
            for pattern in rules.get('patterns', []):
                if re.search(pattern, domain_lower):
                    return category, self._get_subcategory(domain_lower, category)
            
            # Check keywords
            for keyword in rules.get('keywords', []):
                if keyword in domain_lower:
                    return category, self._get_subcategory(domain_lower, category)
        
        # Default categorization
        if domain_lower.endswith('.org'):
            return 'Non_Profit', 'Organization'
        elif domain_lower.endswith('.net'):
            return 'Network', 'Infrastructure'
        elif any(tld in domain_lower for tld in ['.co.uk', '.de', '.fr', '.jp', '.cn']):
            return 'International', 'Foreign'
        else:
            return 'Business', 'Corporate'
    
    def _get_subcategory(self, domain: str, category: str) -> str:
        """Get more specific subcategory based on domain characteristics"""
        if category == 'Email_Providers':
            if 'gmail' in domain:
                return 'Google'
            elif any(x in domain for x in ['outlook', 'hotmail', 'live', 'msn']):
                return 'Microsoft'
            elif 'yahoo' in domain:
                return 'Yahoo'
            else:
                return 'Other'
        elif category == 'Marketing_Outreach':
            if 'outreach' in domain:
                return 'Outreach_Platform'
            elif 'dlvry' in domain:
                return 'Delivery_Service'
            elif 'labs' in domain:
                return 'Labs_Service'
            else:
                return 'General_Marketing'
        elif category == 'Cloud_Services':
            if 'aws' in domain or 'amazon' in domain:
                return 'AWS'
            elif 'azure' in domain or 'microsoft' in domain:
                return 'Azure'
            elif 'google' in domain:
                return 'Google_Cloud'
            else:
                return 'Other_Cloud'
        else:
            return 'General'


class EfficientDomainAnalyzer:
    """Efficient domain analyzer for large datasets"""
    
    def __init__(self):
        self.categorizer = DomainCategorizer()
        self.domain_stats = {}
        self.sender_stats = defaultdict(lambda: defaultdict(int))
        self.receiver_stats = defaultdict(lambda: defaultdict(int))
        self.domain_relationships = defaultdict(set)
        self.time_series = defaultdict(lambda: defaultdict(int))
        
    def process_mailbox_data(self, data_source: Union[str, Dict]) -> None:
        """Process mailbox data from JSON file or dictionary"""
        logger.info("Starting mailbox data processing...")
        
        if isinstance(data_source, str):
            # Load from file
            if data_source.endswith('.json'):
                data = self._load_json_data(data_source)
            elif data_source.endswith('.csv'):
                data = self._load_csv_data(data_source)
            else:
                raise ValueError(f"Unsupported file format: {data_source}")
        else:
            data = data_source
        
        self._process_data(data)
        logger.info("Mailbox data processing completed")
    
    def _load_json_data(self, file_path: str) -> Dict:
        """Load data from JSON file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
            return {}
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error in {file_path}: {e}")
            return {}
    
    def _load_csv_data(self, file_path: str) -> Dict:
        """Load domain data from CSV file and convert to processable format"""
        data = {'domains': []}
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    domain = row.get('domain', '')
                    count = int(row.get('count', 0))
                    if domain:
                        data['domains'].append({
                            'domain': domain,
                            'count': count,
                            'type': 'received'  # Default assumption for CSV data
                        })
            logger.info(f"Loaded {len(data['domains'])} domain records from CSV")
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
        except Exception as e:
            logger.error(f"Error loading CSV file {file_path}: {e}")
        
        return data
    
    def _process_data(self, data: Dict) -> None:
        """Process the loaded data"""
        if 'emails' in data:
            self._process_email_data(data['emails'])
        elif 'domains' in data:
            self._process_domain_data(data['domains'])
        elif 'mailboxes' in data:
            self._process_mailbox_data(data['mailboxes'])
        else:
            logger.warning("No recognized data structure found")
    
    def _process_email_data(self, emails: List[Dict]) -> None:
        """Process individual email records"""
        for email in emails:
            sender = email.get('sender', '')
            recipients = email.get('recipients', [])
            timestamp = email.get('timestamp', '')
            
            if sender:
                sender_domain = self._extract_domain(sender)
                if sender_domain:
                    self._update_domain_stats(sender_domain, 'sent', timestamp)
                    self.sender_stats[sender_domain][sender] += 1
            
            for recipient in recipients:
                if recipient:
                    recipient_domain = self._extract_domain(recipient)
                    if recipient_domain:
                        self._update_domain_stats(recipient_domain, 'received', timestamp)
                        self.receiver_stats[recipient_domain][recipient] += 1
                        
                        if sender_domain and sender_domain != recipient_domain:
                            self.domain_relationships[sender_domain].add(recipient_domain)
    
    def _process_domain_data(self, domains: List[Dict]) -> None:
        """Process domain count data"""
        for domain_info in domains:
            domain = domain_info.get('domain', '')
            count = domain_info.get('count', 0)
            data_type = domain_info.get('type', 'received')
            
            if domain:
                self._update_domain_stats(domain, data_type, None, count)
    
    def _process_mailbox_data(self, mailboxes: Dict) -> None:
        """Process mailbox-specific data"""
        for mailbox, data in mailboxes.items():
            if 'sent' in data:
                for domain, count in data['sent'].items():
                    self._update_domain_stats(domain, 'sent', None, count)
            
            if 'received' in data:
                for domain, count in data['received'].items():
                    self._update_domain_stats(domain, 'received', None, count)
    
    def _extract_domain(self, email: str) -> Optional[str]:
        """Extract domain from email address"""
        if '@' in email:
            return email.split('@')[-1].lower().strip()
        return None
    
    def _update_domain_stats(self, domain: str, email_type: str, timestamp: Optional[str], count: int = 1) -> None:
        """Update statistics for a domain"""
        if domain not in self.domain_stats:
            category, subcategory = self.categorizer.categorize_domain(domain)
            self.domain_stats[domain] = DomainStats(
                domain=domain,
                total_count=0,
                sent_count=0,
                received_count=0,
                unique_senders=0,
                unique_receivers=0,
                category=category,
                subcategory=subcategory,
                first_seen=timestamp,
                last_seen=timestamp
            )
        
        stats = self.domain_stats[domain]
        stats.total_count += count
        
        if email_type == 'sent':
            stats.sent_count += count
        elif email_type == 'received':
            stats.received_count += count
        
        if timestamp:
            if stats.first_seen is None or timestamp < stats.first_seen:
                stats.first_seen = timestamp
            if stats.last_seen is None or timestamp > stats.last_seen:
                stats.last_seen = timestamp
            
            # Update time series data
            date_key = timestamp.split('T')[0] if 'T' in timestamp else timestamp.split(' ')[0]
            self.time_series[domain][date_key] += count
    
    def finalize_analysis(self) -> None:
        """Finalize the analysis by calculating derived statistics"""
        logger.info("Finalizing domain analysis...")
        
        for domain, stats in self.domain_stats.items():
            # Update unique sender/receiver counts
            stats.unique_senders = len(self.sender_stats.get(domain, {}))
            stats.unique_receivers = len(self.receiver_stats.get(domain, {}))
            
            # Calculate average per day
            if stats.first_seen and stats.last_seen:
                try:
                    first_date = datetime.fromisoformat(stats.first_seen.replace('Z', '+00:00'))
                    last_date = datetime.fromisoformat(stats.last_seen.replace('Z', '+00:00'))
                    days_diff = max(1, (last_date - first_date).days + 1)
                    stats.average_per_day = stats.total_count / days_diff
                except:
                    stats.average_per_day = 0
            
            # Get top senders and receivers (top 5)
            domain_senders = self.sender_stats.get(domain, {})
            domain_receivers = self.receiver_stats.get(domain, {})
            
            stats.top_senders = [email for email, _ in 
                               heapq.nlargest(5, domain_senders.items(), key=lambda x: x[1])]
            stats.top_receivers = [email for email, _ in 
                                 heapq.nlargest(5, domain_receivers.items(), key=lambda x: x[1])]
        
        logger.info("Domain analysis finalization completed")
    
    def get_top_domains(self, n: int = 50, sort_by: str = 'total_count') -> List[DomainStats]:
        """Get top N domains sorted by specified metric"""
        return heapq.nlargest(n, self.domain_stats.values(), 
                            key=lambda x: getattr(x, sort_by, 0))
    
    def get_category_summary(self) -> Dict[str, Dict]:
        """Get summary statistics by category"""
        category_stats = defaultdict(lambda: {
            'domain_count': 0,
            'total_emails': 0,
            'sent_emails': 0,
            'received_emails': 0,
            'top_domains': []
        })
        
        for stats in self.domain_stats.values():
            cat_stats = category_stats[stats.category]
            cat_stats['domain_count'] += 1
            cat_stats['total_emails'] += stats.total_count
            cat_stats['sent_emails'] += stats.sent_count
            cat_stats['received_emails'] += stats.received_count
        
        # Get top domains per category
        for category in category_stats:
            category_domains = [stats for stats in self.domain_stats.values() 
                              if stats.category == category]
            category_stats[category]['top_domains'] = [
                stats.domain for stats in 
                heapq.nlargest(5, category_domains, key=lambda x: x.total_count)
            ]
        
        return dict(category_stats)
    
    def generate_comprehensive_report(self) -> Dict[str, Any]:
        """Generate comprehensive domain analysis report"""
        logger.info("Generating comprehensive report...")
        
        report = {
            'metadata': {
                'generated_at': datetime.now(timezone.utc).isoformat(),
                'total_domains': len(self.domain_stats),
                'analysis_version': '1.0'
            },
            'summary_statistics': {
                'total_emails': sum(stats.total_count for stats in self.domain_stats.values()),
                'total_sent': sum(stats.sent_count for stats in self.domain_stats.values()),
                'total_received': sum(stats.received_count for stats in self.domain_stats.values()),
                'unique_domains': len(self.domain_stats),
                'unique_categories': len(set(stats.category for stats in self.domain_stats.values()))
            },
            'top_domains': {
                'by_total_volume': [asdict(stats) for stats in self.get_top_domains(20, 'total_count')],
                'by_sent_volume': [asdict(stats) for stats in self.get_top_domains(20, 'sent_count')],
                'by_received_volume': [asdict(stats) for stats in self.get_top_domains(20, 'received_count')],
                'by_unique_senders': [asdict(stats) for stats in self.get_top_domains(20, 'unique_senders')],
                'by_unique_receivers': [asdict(stats) for stats in self.get_top_domains(20, 'unique_receivers')]
            },
            'category_analysis': self.get_category_summary(),
            'domain_details': {domain: asdict(stats) for domain, stats in self.domain_stats.items()},
            'domain_relationships': {
                domain: list(related) for domain, related in self.domain_relationships.items()
            }
        }
        
        logger.info("Comprehensive report generated")
        return report
    
    def save_analysis(self, output_file: str = 'domain_analysis.json') -> None:
        """Save analysis results to JSON file"""
        report = self.generate_comprehensive_report()
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            logger.info(f"Analysis saved to {output_file}")
        except Exception as e:
            logger.error(f"Error saving analysis to {output_file}: {e}")


def main():
    """Main execution function"""
    logger.info("Starting Domain Aggregation and Analysis")
    
    # Initialize analyzer
    analyzer = EfficientDomainAnalyzer()
    
    # Define possible data sources
    base_path = "/Users/muhammadfarhantahir/Documents/googledomains"
    possible_sources = [
        os.path.join(base_path, "mailbox_data.json"),
        os.path.join(base_path, "final_received_domains_20250809_071241.csv"),
        os.path.join(base_path, "comprehensive_received_20250809_065047.csv")
    ]
    
    # Find and process available data sources
    data_found = False
    for source in possible_sources:
        if os.path.exists(source):
            logger.info(f"Processing data from: {source}")
            analyzer.process_mailbox_data(source)
            data_found = True
            break
    
    if not data_found:
        logger.warning("No data sources found. Creating sample data for demonstration...")
        # Create sample data structure
        sample_data = {
            'domains': [
                {'domain': 'microsoft.com', 'count': 100, 'type': 'received'},
                {'domain': 'gmail.com', 'count': 250, 'type': 'received'},
                {'domain': 'company.com', 'count': 50, 'type': 'sent'},
                {'domain': 'outreach.marketing.com', 'count': 25, 'type': 'received'},
                {'domain': 'aws.amazon.com', 'count': 15, 'type': 'received'}
            ]
        }
        analyzer._process_data(sample_data)
    
    # Finalize analysis
    analyzer.finalize_analysis()
    
    # Generate and save comprehensive analysis
    output_file = os.path.join(base_path, "domain_analysis.json")
    analyzer.save_analysis(output_file)
    
    # Print summary statistics
    report = analyzer.generate_comprehensive_report()
    print("\n" + "="*60)
    print("DOMAIN ANALYSIS SUMMARY")
    print("="*60)
    print(f"Total Domains Analyzed: {report['metadata']['total_domains']:,}")
    print(f"Total Email Volume: {report['summary_statistics']['total_emails']:,}")
    print(f"Sent Emails: {report['summary_statistics']['total_sent']:,}")
    print(f"Received Emails: {report['summary_statistics']['total_received']:,}")
    print(f"Unique Categories: {report['summary_statistics']['unique_categories']}")
    
    print("\nTop 10 Domains by Volume:")
    print("-" * 40)
    for i, domain_stats in enumerate(report['top_domains']['by_total_volume'][:10], 1):
        print(f"{i:2d}. {domain_stats['domain']:<30} {domain_stats['total_count']:>8,} ({domain_stats['category']})")
    
    print("\nCategory Breakdown:")
    print("-" * 40)
    for category, stats in report['category_analysis'].items():
        print(f"{category:<20} {stats['domain_count']:>6} domains, {stats['total_emails']:>8,} emails")
    
    print(f"\nDetailed analysis saved to: {output_file}")
    print("="*60)
    
    logger.info("Domain analysis completed successfully")


if __name__ == "__main__":
    main()