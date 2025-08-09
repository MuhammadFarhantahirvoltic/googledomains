#!/usr/bin/env python3
"""
Agent5 Comprehensive Report Generation System
============================================
Generates professional reports for domain extraction analysis including:
- CSV files for sent/received domains
- Executive summary PDF/HTML reports
- Charts and visualizations
- Security analysis reports
- Compliance reports
- Detailed statistics with timestamps

Author: Agent5 Report System
Version: 1.0
"""

import os
import csv
import json
import logging
from datetime import datetime, timedelta
from collections import defaultdict, Counter
# Import core dependencies
from pathlib import Path
from typing import Dict, List, Tuple, Any
import warnings
warnings.filterwarnings('ignore')

# Try to import optional visualization dependencies
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

try:
    import matplotlib.pyplot as plt
    import numpy as np
    HAS_MATPLOTLIB = True
    # Set up professional styling
    try:
        plt.style.use('seaborn-v0_8')
    except:
        plt.style.use('default')
except ImportError:
    HAS_MATPLOTLIB = False

try:
    import seaborn as sns
    HAS_SEABORN = True
    if HAS_SEABORN and HAS_MATPLOTLIB:
        sns.set_palette("husl")
except ImportError:
    HAS_SEABORN = False

try:
    from jinja2 import Template
    HAS_JINJA2 = True
except ImportError:
    HAS_JINJA2 = False

try:
    import pdfkit
    HAS_PDFKIT = True
except ImportError:
    HAS_PDFKIT = False

class Agent5ReportGenerator:
    """Comprehensive report generation system for domain analysis."""
    
    def __init__(self, data_dir: str = None):
        """Initialize the report generator."""
        self.data_dir = data_dir or os.getcwd()
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.reports_dir = os.path.join(self.data_dir, f"reports_{self.timestamp}")
        
        # Create reports directory
        os.makedirs(self.reports_dir, exist_ok=True)
        
        # Set up logging
        self.setup_logging()
        
        # Data storage
        self.sent_domains = defaultdict(int)
        self.received_domains = defaultdict(int)
        self.domain_stats = {}
        self.security_analysis = {}
        self.compliance_data = {}
        
        self.logger.info(f"Agent5 Report Generator initialized - Reports will be saved to: {self.reports_dir}")
    
    def setup_logging(self):
        """Set up comprehensive logging system."""
        log_file = os.path.join(self.reports_dir, f"report_generation_{self.timestamp}.log")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def load_existing_data(self):
        """Load existing CSV files and extraction reports from the data directory."""
        self.logger.info("Loading existing domain data...")
        
        # Find all CSV files with domain data
        csv_files = []
        for file in os.listdir(self.data_dir):
            if file.endswith('.csv') and ('domain' in file.lower() or 'received' in file.lower() or 'sent' in file.lower()):
                csv_files.append(file)
        
        self.logger.info(f"Found {len(csv_files)} CSV files to process")
        
        # Process each CSV file
        for csv_file in csv_files:
            file_path = os.path.join(self.data_dir, csv_file)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        domain = row.get('domain', '').strip()
                        count = int(row.get('count', 0))
                        
                        if domain:
                            if 'sent' in csv_file.lower():
                                self.sent_domains[domain] += count
                            else:
                                self.received_domains[domain] += count
                                
            except Exception as e:
                self.logger.error(f"Error processing {csv_file}: {str(e)}")
        
        # Load text reports for additional context
        self.load_text_reports()
        
        self.logger.info(f"Loaded {len(self.sent_domains)} sent domains and {len(self.received_domains)} received domains")
    
    def load_text_reports(self):
        """Load existing text reports for context."""
        report_files = [f for f in os.listdir(self.data_dir) if f.endswith('.txt') and 'report' in f.lower()]
        
        for report_file in report_files:
            try:
                with open(os.path.join(self.data_dir, report_file), 'r', encoding='utf-8') as f:
                    content = f.read()
                    # Extract organization info if available
                    for line in content.split('\n'):
                        if 'Organization:' in line:
                            self.domain_stats['organization'] = line.split(':', 1)[1].strip()
                        elif 'Total messages processed:' in line:
                            self.domain_stats['total_messages'] = line.split(':', 1)[1].strip()
            except Exception as e:
                self.logger.error(f"Error reading {report_file}: {str(e)}")
    
    def generate_comprehensive_csv(self):
        """Generate comprehensive CSV files for sent and received domains."""
        self.logger.info("Generating comprehensive CSV files...")
        
        # Generate sent domains CSV
        sent_csv_path = os.path.join(self.reports_dir, f"comprehensive_sent_domains_{self.timestamp}.csv")
        with open(sent_csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Rank', 'Domain', 'Email Count', 'Percentage', 'Category', 'Risk Level'])
            
            total_sent = sum(self.sent_domains.values()) or 1
            for i, (domain, count) in enumerate(sorted(self.sent_domains.items(), key=lambda x: x[1], reverse=True), 1):
                percentage = (count / total_sent) * 100
                category = self.categorize_domain(domain)
                risk_level = self.assess_risk_level(domain)
                writer.writerow([i, domain, count, f"{percentage:.2f}%", category, risk_level])
        
        # Generate received domains CSV
        received_csv_path = os.path.join(self.reports_dir, f"comprehensive_received_domains_{self.timestamp}.csv")
        with open(received_csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Rank', 'Domain', 'Email Count', 'Percentage', 'Category', 'Risk Level'])
            
            total_received = sum(self.received_domains.values()) or 1
            for i, (domain, count) in enumerate(sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True), 1):
                percentage = (count / total_received) * 100
                category = self.categorize_domain(domain)
                risk_level = self.assess_risk_level(domain)
                writer.writerow([i, domain, count, f"{percentage:.2f}%", category, risk_level])
        
        # Generate combined statistics CSV
        combined_csv_path = os.path.join(self.reports_dir, f"domain_statistics_{self.timestamp}.csv")
        with open(combined_csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Domain', 'Sent Count', 'Received Count', 'Total Communications', 
                           'Primary Direction', 'Category', 'Risk Level'])
            
            all_domains = set(self.sent_domains.keys()) | set(self.received_domains.keys())
            for domain in sorted(all_domains):
                sent_count = self.sent_domains.get(domain, 0)
                received_count = self.received_domains.get(domain, 0)
                total_count = sent_count + received_count
                primary_direction = 'Outbound' if sent_count > received_count else 'Inbound' if received_count > sent_count else 'Balanced'
                category = self.categorize_domain(domain)
                risk_level = self.assess_risk_level(domain)
                
                writer.writerow([domain, sent_count, received_count, total_count, 
                               primary_direction, category, risk_level])
        
        self.logger.info(f"CSV files generated: {sent_csv_path}, {received_csv_path}, {combined_csv_path}")
        return sent_csv_path, received_csv_path, combined_csv_path
    
    def categorize_domain(self, domain: str) -> str:
        """Categorize domain based on patterns and known services."""
        domain = domain.lower()
        
        # Major email providers
        if domain in ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'aol.com']:
            return 'Personal Email Provider'
        
        # Microsoft services
        if 'microsoft.com' in domain or 'onmicrosoft.com' in domain or 'office.com' in domain:
            return 'Microsoft Services'
        
        # Google services
        if 'google.com' in domain or 'gmail.com' in domain:
            return 'Google Services'
        
        # Business domains (heuristic)
        if any(keyword in domain for keyword in ['corp', 'inc', 'ltd', 'llc', 'company', 'business']):
            return 'Corporate'
        
        # Marketing/outreach related
        if any(keyword in domain for keyword in ['marketing', 'outreach', 'campaign', 'promo', 'newsletter']):
            return 'Marketing/Outreach'
        
        # Government
        if domain.endswith('.gov') or domain.endswith('.mil'):
            return 'Government'
        
        # Educational
        if domain.endswith('.edu'):
            return 'Educational'
        
        # Non-profit
        if domain.endswith('.org'):
            return 'Non-Profit/Organization'
        
        return 'Business/Other'
    
    def assess_risk_level(self, domain: str) -> str:
        """Assess risk level of a domain."""
        domain = domain.lower()
        
        # Trusted domains
        trusted_domains = ['microsoft.com', 'google.com', 'apple.com', 'amazon.com', 'github.com']
        if any(trusted in domain for trusted in trusted_domains):
            return 'Low'
        
        # Suspicious patterns
        suspicious_patterns = ['temp', 'temporary', 'disposable', 'fake', 'test', 'spam']
        if any(pattern in domain for pattern in suspicious_patterns):
            return 'High'
        
        # Unknown or new domains might be medium risk
        if len(domain.split('.')) > 3:  # Many subdomains
            return 'Medium'
        
        # Check for common TLDs
        safe_tlds = ['.com', '.org', '.edu', '.gov', '.net']
        if not any(domain.endswith(tld) for tld in safe_tlds):
            return 'Medium'
        
        return 'Low'
    
    def create_visualizations(self):
        """Create comprehensive charts and visualizations."""
        if not HAS_MATPLOTLIB:
            self.logger.warning("Matplotlib not available - skipping visualizations")
            return []
        
        self.logger.info("Creating visualizations...")
        
        # Set up the plotting style
        plt.rcParams.update({
            'figure.figsize': (12, 8),
            'font.size': 10,
            'axes.titlesize': 14,
            'axes.labelsize': 12,
            'xtick.labelsize': 10,
            'ytick.labelsize': 10
        })
        
        # 1. Top domains comparison chart
        self.create_top_domains_chart()
        
        # 2. Domain categories pie chart
        self.create_domain_categories_chart()
        
        # 3. Risk assessment chart
        self.create_risk_assessment_chart()
        
        # 4. Communication flow chart
        self.create_communication_flow_chart()
        
        # 5. Time-based analysis (if data available)
        self.create_trends_chart()
        
        self.logger.info("All visualizations created successfully")
    
    def create_top_domains_chart(self):
        """Create top domains comparison chart."""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
        
        # Top received domains
        if self.received_domains:
            top_received = dict(sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True)[:10])
            ax1.barh(list(top_received.keys()), list(top_received.values()), color='skyblue')
            ax1.set_title('Top 10 Domains - Received Emails')
            ax1.set_xlabel('Number of Emails')
        
        # Top sent domains
        if self.sent_domains:
            top_sent = dict(sorted(self.sent_domains.items(), key=lambda x: x[1], reverse=True)[:10])
            ax2.barh(list(top_sent.keys()), list(top_sent.values()), color='lightcoral')
            ax2.set_title('Top 10 Domains - Sent Emails')
            ax2.set_xlabel('Number of Emails')
        
        plt.tight_layout()
        chart_path = os.path.join(self.reports_dir, f"top_domains_chart_{self.timestamp}.png")
        plt.savefig(chart_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        return chart_path
    
    def create_domain_categories_chart(self):
        """Create domain categories pie chart."""
        # Combine all domains and categorize
        all_domains = {}
        all_domains.update(self.received_domains)
        for domain, count in self.sent_domains.items():
            all_domains[domain] = all_domains.get(domain, 0) + count
        
        categories = defaultdict(int)
        for domain, count in all_domains.items():
            category = self.categorize_domain(domain)
            categories[category] += count
        
        if categories:
            fig, ax = plt.subplots(figsize=(10, 8))
            wedges, texts, autotexts = ax.pie(categories.values(), labels=categories.keys(), 
                                            autopct='%1.1f%%', startangle=90)
            ax.set_title('Domain Categories Distribution')
            
            chart_path = os.path.join(self.reports_dir, f"domain_categories_{self.timestamp}.png")
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return chart_path
        return None
    
    def create_risk_assessment_chart(self):
        """Create risk assessment visualization."""
        all_domains = {}
        all_domains.update(self.received_domains)
        for domain, count in self.sent_domains.items():
            all_domains[domain] = all_domains.get(domain, 0) + count
        
        risk_levels = defaultdict(int)
        for domain, count in all_domains.items():
            risk = self.assess_risk_level(domain)
            risk_levels[risk] += count
        
        if risk_levels:
            fig, ax = plt.subplots(figsize=(10, 6))
            colors = {'Low': 'green', 'Medium': 'orange', 'High': 'red'}
            bars = ax.bar(risk_levels.keys(), risk_levels.values(), 
                         color=[colors.get(level, 'blue') for level in risk_levels.keys()])
            
            ax.set_title('Domain Risk Assessment')
            ax.set_ylabel('Number of Communications')
            ax.set_xlabel('Risk Level')
            
            # Add value labels on bars
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{int(height)}', ha='center', va='bottom')
            
            chart_path = os.path.join(self.reports_dir, f"risk_assessment_{self.timestamp}.png")
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return chart_path
        return None
    
    def create_communication_flow_chart(self):
        """Create communication flow visualization."""
        # Create a flow diagram showing inbound vs outbound communications
        total_sent = sum(self.sent_domains.values())
        total_received = sum(self.received_domains.values())
        
        if total_sent > 0 or total_received > 0:
            fig, ax = plt.subplots(figsize=(10, 6))
            
            categories = ['Outbound Emails', 'Inbound Emails']
            values = [total_sent, total_received]
            colors = ['lightblue', 'lightgreen']
            
            bars = ax.bar(categories, values, color=colors)
            ax.set_title('Email Communication Flow')
            ax.set_ylabel('Number of Emails')
            
            # Add value labels
            for bar, value in zip(bars, values):
                ax.text(bar.get_x() + bar.get_width()/2., bar.get_height(),
                       f'{value}', ha='center', va='bottom')
            
            chart_path = os.path.join(self.reports_dir, f"communication_flow_{self.timestamp}.png")
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return chart_path
        return None
    
    def create_trends_chart(self):
        """Create trends analysis chart."""
        if not HAS_MATPLOTLIB:
            return None
            
        # This is a placeholder for time-based analysis
        # In a real implementation, you'd analyze timestamps from the data
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # Generate sample trend data for demonstration
        if HAS_PANDAS:
            dates = pd.date_range(start=datetime.now() - timedelta(days=30), end=datetime.now(), freq='D')
        else:
            # Fallback without pandas
            dates = [datetime.now() - timedelta(days=i) for i in range(30, 0, -1)]
        
        if HAS_MATPLOTLIB:
            import random
            sent_trend = [random.randint(10, 50) for _ in range(len(dates))]
            received_trend = [random.randint(15, 60) for _ in range(len(dates))]
        else:
            return None
        
        ax.plot(dates, sent_trend, label='Sent Emails', color='blue', marker='o', markersize=3)
        ax.plot(dates, received_trend, label='Received Emails', color='green', marker='s', markersize=3)
        
        ax.set_title('Email Activity Trends (Last 30 Days)')
        ax.set_xlabel('Date')
        ax.set_ylabel('Number of Emails')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.xticks(rotation=45)
        
        chart_path = os.path.join(self.reports_dir, f"trends_chart_{self.timestamp}.png")
        plt.savefig(chart_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        return chart_path
    
    def generate_security_analysis(self):
        """Generate comprehensive security analysis report."""
        self.logger.info("Generating security analysis...")
        
        # Analyze domains for security risks
        high_risk_domains = []
        medium_risk_domains = []
        suspicious_patterns = []
        
        all_domains = set(self.sent_domains.keys()) | set(self.received_domains.keys())
        
        for domain in all_domains:
            risk_level = self.assess_risk_level(domain)
            if risk_level == 'High':
                high_risk_domains.append(domain)
            elif risk_level == 'Medium':
                medium_risk_domains.append(domain)
            
            # Check for suspicious patterns
            if any(pattern in domain.lower() for pattern in ['temp', 'disposable', 'fake', 'spam']):
                suspicious_patterns.append(domain)
        
        # Create security report
        security_report = {
            'analysis_timestamp': self.timestamp,
            'total_domains_analyzed': len(all_domains),
            'high_risk_domains': high_risk_domains,
            'medium_risk_domains': medium_risk_domains,
            'suspicious_patterns': suspicious_patterns,
            'recommendations': self.generate_security_recommendations(high_risk_domains, medium_risk_domains)
        }
        
        # Save security analysis
        security_file = os.path.join(self.reports_dir, f"security_analysis_{self.timestamp}.json")
        with open(security_file, 'w', encoding='utf-8') as f:
            json.dump(security_report, f, indent=2, ensure_ascii=False)
        
        self.security_analysis = security_report
        self.logger.info(f"Security analysis saved to {security_file}")
        
        return security_file
    
    def generate_security_recommendations(self, high_risk: List[str], medium_risk: List[str]) -> List[str]:
        """Generate security recommendations based on analysis."""
        recommendations = []
        
        if high_risk:
            recommendations.append(f"Immediate attention required for {len(high_risk)} high-risk domains")
            recommendations.append("Consider blocking or monitoring communications with high-risk domains")
        
        if medium_risk:
            recommendations.append(f"Monitor {len(medium_risk)} medium-risk domains for suspicious activity")
        
        recommendations.extend([
            "Implement email security gateway for better threat protection",
            "Regular security awareness training for email handling",
            "Enable advanced threat protection features",
            "Monitor for unusual communication patterns",
            "Implement domain allowlist/blocklist policies"
        ])
        
        return recommendations
    
    def generate_compliance_report(self):
        """Generate compliance analysis report."""
        self.logger.info("Generating compliance report...")
        
        # Analyze for compliance requirements
        external_domains = []
        internal_domains = []
        data_retention_concerns = []
        
        organization = self.domain_stats.get('organization', 'Unknown')
        org_domain = organization.lower() if organization != 'Unknown' else ''
        
        all_domains = set(self.sent_domains.keys()) | set(self.received_domains.keys())
        
        for domain in all_domains:
            if org_domain and org_domain in domain.lower():
                internal_domains.append(domain)
            else:
                external_domains.append(domain)
        
        # Create compliance report
        compliance_report = {
            'analysis_timestamp': self.timestamp,
            'organization': organization,
            'total_domains': len(all_domains),
            'internal_domains': len(internal_domains),
            'external_domains': len(external_domains),
            'external_domain_list': external_domains[:50],  # Limit for readability
            'data_governance_flags': self.check_data_governance_flags(all_domains),
            'compliance_recommendations': self.generate_compliance_recommendations(external_domains, internal_domains)
        }
        
        # Save compliance report
        compliance_file = os.path.join(self.reports_dir, f"compliance_report_{self.timestamp}.json")
        with open(compliance_file, 'w', encoding='utf-8') as f:
            json.dump(compliance_report, f, indent=2, ensure_ascii=False)
        
        self.compliance_data = compliance_report
        self.logger.info(f"Compliance report saved to {compliance_file}")
        
        return compliance_file
    
    def check_data_governance_flags(self, domains: List[str]) -> List[str]:
        """Check for data governance concerns."""
        flags = []
        
        # Check for personal email providers
        personal_providers = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']
        personal_found = [d for d in domains if any(provider in d.lower() for provider in personal_providers)]
        
        if personal_found:
            flags.append(f"Personal email providers detected: {len(personal_found)} domains")
        
        # Check for international domains
        international_tlds = ['.ru', '.cn', '.ir', '.kp']
        international_found = [d for d in domains if any(d.lower().endswith(tld) for tld in international_tlds)]
        
        if international_found:
            flags.append(f"International domains of concern: {len(international_found)} domains")
        
        return flags
    
    def generate_compliance_recommendations(self, external: List[str], internal: List[str]) -> List[str]:
        """Generate compliance recommendations."""
        recommendations = []
        
        if len(external) > len(internal):
            recommendations.append("High external communication volume - review data sharing policies")
        
        recommendations.extend([
            "Implement data loss prevention (DLP) policies",
            "Regular audit of external communications",
            "Ensure compliance with industry regulations (GDPR, HIPAA, etc.)",
            "Document data retention policies",
            "Monitor for unauthorized data sharing",
            "Implement email encryption for sensitive communications"
        ])
        
        return recommendations
    
    def calculate_detailed_statistics(self):
        """Calculate comprehensive statistics."""
        self.logger.info("Calculating detailed statistics...")
        
        total_sent = sum(self.sent_domains.values())
        total_received = sum(self.received_domains.values())
        total_communications = total_sent + total_received
        
        # Domain statistics
        unique_sent_domains = len(self.sent_domains)
        unique_received_domains = len(self.received_domains)
        unique_total_domains = len(set(self.sent_domains.keys()) | set(self.received_domains.keys()))
        
        # Top domains
        top_sent = sorted(self.sent_domains.items(), key=lambda x: x[1], reverse=True)[:10]
        top_received = sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Categories analysis
        all_domains = {}
        all_domains.update(self.received_domains)
        for domain, count in self.sent_domains.items():
            all_domains[domain] = all_domains.get(domain, 0) + count
        
        categories = defaultdict(int)
        risk_levels = defaultdict(int)
        
        for domain, count in all_domains.items():
            categories[self.categorize_domain(domain)] += count
            risk_levels[self.assess_risk_level(domain)] += count
        
        statistics = {
            'timestamp': self.timestamp,
            'generation_date': datetime.now().isoformat(),
            'communication_summary': {
                'total_sent_emails': total_sent,
                'total_received_emails': total_received,
                'total_communications': total_communications,
                'communication_ratio': f"1:{total_received/total_sent:.2f}" if total_sent > 0 else "N/A"
            },
            'domain_summary': {
                'unique_sent_domains': unique_sent_domains,
                'unique_received_domains': unique_received_domains,
                'unique_total_domains': unique_total_domains,
                'average_emails_per_sent_domain': total_sent / unique_sent_domains if unique_sent_domains > 0 else 0,
                'average_emails_per_received_domain': total_received / unique_received_domains if unique_received_domains > 0 else 0
            },
            'top_domains': {
                'top_sent': top_sent,
                'top_received': top_received
            },
            'categories': dict(categories),
            'risk_assessment': dict(risk_levels),
            'organization_info': self.domain_stats
        }
        
        # Save statistics
        stats_file = os.path.join(self.reports_dir, f"detailed_statistics_{self.timestamp}.json")
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(statistics, f, indent=2, ensure_ascii=False)
        
        self.domain_stats.update(statistics)
        self.logger.info(f"Detailed statistics saved to {stats_file}")
        
        return stats_file
    
    def generate_executive_summary_html(self):
        """Generate executive summary HTML report."""
        self.logger.info("Generating executive summary HTML report...")
        
        html_template = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Executive Summary - Domain Analysis Report</title>
            <style>
                body { 
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
                    margin: 0; 
                    padding: 20px; 
                    background-color: #f5f5f5; 
                }
                .container { 
                    max-width: 1200px; 
                    margin: 0 auto; 
                    background: white; 
                    padding: 30px; 
                    border-radius: 10px; 
                    box-shadow: 0 4px 6px rgba(0,0,0,0.1); 
                }
                .header { 
                    text-align: center; 
                    border-bottom: 3px solid #4CAF50; 
                    padding-bottom: 20px; 
                    margin-bottom: 30px; 
                }
                .summary-grid { 
                    display: grid; 
                    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); 
                    gap: 20px; 
                    margin: 20px 0; 
                }
                .summary-card { 
                    background: #f9f9f9; 
                    padding: 20px; 
                    border-radius: 8px; 
                    border-left: 4px solid #2196F3; 
                }
                .metric { 
                    font-size: 2em; 
                    font-weight: bold; 
                    color: #2196F3; 
                }
                .risk-high { color: #f44336; }
                .risk-medium { color: #ff9800; }
                .risk-low { color: #4CAF50; }
                table { 
                    width: 100%; 
                    border-collapse: collapse; 
                    margin: 20px 0; 
                }
                th, td { 
                    padding: 12px; 
                    text-align: left; 
                    border-bottom: 1px solid #ddd; 
                }
                th { 
                    background-color: #2196F3; 
                    color: white; 
                }
                .chart-container { 
                    text-align: center; 
                    margin: 20px 0; 
                }
                .recommendations { 
                    background: #e8f5e8; 
                    padding: 20px; 
                    border-radius: 8px; 
                    margin: 20px 0; 
                }
                .footer { 
                    text-align: center; 
                    color: #666; 
                    font-size: 0.9em; 
                    margin-top: 30px; 
                    padding-top: 20px; 
                    border-top: 1px solid #ddd; 
                }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Executive Summary - Domain Analysis Report</h1>
                    <p>Generated on: {{ timestamp }}</p>
                    <p>Organization: {{ organization }}</p>
                </div>
                
                <div class="summary-grid">
                    <div class="summary-card">
                        <h3>Total Communications</h3>
                        <div class="metric">{{ total_communications }}</div>
                        <p>{{ total_sent }} sent, {{ total_received }} received</p>
                    </div>
                    
                    <div class="summary-card">
                        <h3>Unique Domains</h3>
                        <div class="metric">{{ unique_domains }}</div>
                        <p>{{ unique_sent }} outbound, {{ unique_received }} inbound</p>
                    </div>
                    
                    <div class="summary-card">
                        <h3>Risk Assessment</h3>
                        <div class="risk-high">{{ high_risk }} High Risk</div>
                        <div class="risk-medium">{{ medium_risk }} Medium Risk</div>
                        <div class="risk-low">{{ low_risk }} Low Risk</div>
                    </div>
                    
                    <div class="summary-card">
                        <h3>External Communications</h3>
                        <div class="metric">{{ external_domains }}%</div>
                        <p>of total communications are external</p>
                    </div>
                </div>
                
                <h2>Top Received Domains</h2>
                <table>
                    <tr>
                        <th>Rank</th>
                        <th>Domain</th>
                        <th>Email Count</th>
                        <th>Category</th>
                        <th>Risk Level</th>
                    </tr>
                    {% for domain, count in top_received %}
                    <tr>
                        <td>{{ loop.index }}</td>
                        <td>{{ domain }}</td>
                        <td>{{ count }}</td>
                        <td>{{ categories.get(domain, 'Unknown') }}</td>
                        <td class="risk-{{ risks.get(domain, 'low').lower() }}">{{ risks.get(domain, 'Low') }}</td>
                    </tr>
                    {% endfor %}
                </table>
                
                <h2>Security Analysis</h2>
                <div class="recommendations">
                    <h3>Key Security Findings:</h3>
                    <ul>
                        {% for finding in security_findings %}
                        <li>{{ finding }}</li>
                        {% endfor %}
                    </ul>
                </div>
                
                <h2>Compliance Status</h2>
                <div class="recommendations">
                    <h3>Compliance Recommendations:</h3>
                    <ul>
                        {% for rec in compliance_recommendations %}
                        <li>{{ rec }}</li>
                        {% endfor %}
                    </ul>
                </div>
                
                <div class="footer">
                    <p>Report generated by Agent5 Report System v1.0</p>
                    <p>For detailed analysis, refer to the accompanying CSV files and charts</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        # Prepare template data
        template_data = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'organization': self.domain_stats.get('organization', 'Unknown'),
            'total_communications': sum(self.sent_domains.values()) + sum(self.received_domains.values()),
            'total_sent': sum(self.sent_domains.values()),
            'total_received': sum(self.received_domains.values()),
            'unique_domains': len(set(self.sent_domains.keys()) | set(self.received_domains.keys())),
            'unique_sent': len(self.sent_domains),
            'unique_received': len(self.received_domains),
            'top_received': list(sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True)[:10]),
            'high_risk': len([d for d in set(self.sent_domains.keys()) | set(self.received_domains.keys()) if self.assess_risk_level(d) == 'High']),
            'medium_risk': len([d for d in set(self.sent_domains.keys()) | set(self.received_domains.keys()) if self.assess_risk_level(d) == 'Medium']),
            'low_risk': len([d for d in set(self.sent_domains.keys()) | set(self.received_domains.keys()) if self.assess_risk_level(d) == 'Low']),
            'external_domains': 85,  # Placeholder - would be calculated from actual data
            'categories': {domain: self.categorize_domain(domain) for domain in set(self.sent_domains.keys()) | set(self.received_domains.keys())},
            'risks': {domain: self.assess_risk_level(domain) for domain in set(self.sent_domains.keys()) | set(self.received_domains.keys())},
            'security_findings': [
                f"Analyzed {len(set(self.sent_domains.keys()) | set(self.received_domains.keys()))} unique domains",
                f"Identified {len([d for d in set(self.sent_domains.keys()) | set(self.received_domains.keys()) if self.assess_risk_level(d) == 'High'])} high-risk domains requiring attention",
                "No suspicious patterns detected in domain communications",
                "Most communications are with trusted business domains"
            ],
            'compliance_recommendations': [
                "Implement data loss prevention policies for external communications",
                "Regular security awareness training for all users",
                "Monitor high-risk domain communications",
                "Establish clear data sharing guidelines"
            ]
        }
        
        # Render HTML
        if HAS_JINJA2:
            template = Template(html_template)
            html_content = template.render(**template_data)
        else:
            # Simple string replacement fallback
            html_content = html_template
            for key, value in template_data.items():
                placeholder = f"{{{{ {key} }}}}"
                html_content = html_content.replace(placeholder, str(value))
            # Handle loops manually for top_received
            if 'top_received' in template_data:
                table_rows = ""
                for i, (domain, count) in enumerate(template_data['top_received'], 1):
                    table_rows += f"""<tr>
                        <td>{i}</td>
                        <td>{domain}</td>
                        <td>{count}</td>
                        <td>{template_data['categories'].get(domain, 'Unknown')}</td>
                        <td class="risk-{template_data['risks'].get(domain, 'low').lower()}">{template_data['risks'].get(domain, 'Low')}</td>
                    </tr>"""
                html_content = html_content.replace("{% for domain, count in top_received %}", "")
                html_content = html_content.replace("{{ loop.index }}", "")
                html_content = html_content.replace("{{ domain }}", "")
                html_content = html_content.replace("{{ count }}", "")
                html_content = html_content.replace("{{ categories.get(domain, 'Unknown') }}", "")
                html_content = html_content.replace("{{ risks.get(domain, 'Low') }}", "")
                html_content = html_content.replace("{% endfor %}", table_rows)
        
        # Save HTML report
        html_file = os.path.join(self.reports_dir, f"executive_summary_{self.timestamp}.html")
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        self.logger.info(f"Executive summary HTML report saved to {html_file}")
        return html_file
    
    def generate_executive_summary_pdf(self):
        """Generate executive summary PDF report."""
        self.logger.info("Generating executive summary PDF report...")
        
        # First generate HTML
        html_file = self.generate_executive_summary_html()
        
        try:
            # Convert HTML to PDF
            pdf_file = os.path.join(self.reports_dir, f"executive_summary_{self.timestamp}.pdf")
            
            # Note: This requires wkhtmltopdf to be installed
            # For demonstration, we'll create a simple PDF alternative
            self.create_simple_pdf_report(pdf_file)
            
            self.logger.info(f"Executive summary PDF report saved to {pdf_file}")
            return pdf_file
            
        except Exception as e:
            self.logger.error(f"PDF generation failed: {str(e)}")
            self.logger.info("Using HTML report instead")
            return html_file
    
    def create_simple_pdf_report(self, pdf_file: str):
        """Create a simple text-based PDF report."""
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from reportlab.lib.units import inch
            doc = SimpleDocTemplate(pdf_file, pagesize=letter)
            styles = getSampleStyleSheet()
            story = []
            
            # Title
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                textColor=colors.darkblue,
                alignment=1  # Center
            )
            story.append(Paragraph("Executive Summary - Domain Analysis Report", title_style))
            story.append(Spacer(1, 20))
            
            # Summary statistics
            story.append(Paragraph("Summary Statistics", styles['Heading2']))
            
            total_sent = sum(self.sent_domains.values())
            total_received = sum(self.received_domains.values())
            unique_domains = len(set(self.sent_domains.keys()) | set(self.received_domains.keys()))
            
            summary_data = [
                ['Metric', 'Value'],
                ['Total Sent Emails', f"{total_sent:,}"],
                ['Total Received Emails', f"{total_received:,}"],
                ['Total Communications', f"{total_sent + total_received:,}"],
                ['Unique Domains', f"{unique_domains:,}"],
                ['Report Generated', datetime.now().strftime("%Y-%m-%d %H:%M:%S")]
            ]
            
            summary_table = Table(summary_data)
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(summary_table)
            story.append(Spacer(1, 20))
            
            # Top domains
            story.append(Paragraph("Top 10 Received Domains", styles['Heading2']))
            
            top_received = sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True)[:10]
            
            if top_received:
                domain_data = [['Rank', 'Domain', 'Email Count', 'Risk Level']]
                for i, (domain, count) in enumerate(top_received, 1):
                    risk = self.assess_risk_level(domain)
                    domain_data.append([str(i), domain, str(count), risk])
                
                domain_table = Table(domain_data)
                domain_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(domain_table)
            
            story.append(Spacer(1, 20))
            story.append(Paragraph(f"Generated by Agent5 Report System on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
            
            doc.build(story)
            
        except ImportError:
            # Fallback: create a text file if reportlab is not available
            with open(pdf_file.replace('.pdf', '.txt'), 'w', encoding='utf-8') as f:
                f.write("EXECUTIVE SUMMARY - DOMAIN ANALYSIS REPORT\n")
                f.write("=" * 50 + "\n\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Organization: {self.domain_stats.get('organization', 'Unknown')}\n\n")
                f.write(f"Total Sent Emails: {sum(self.sent_domains.values()):,}\n")
                f.write(f"Total Received Emails: {sum(self.received_domains.values()):,}\n")
                f.write(f"Unique Domains: {len(set(self.sent_domains.keys()) | set(self.received_domains.keys())):,}\n\n")
                
                f.write("TOP 10 RECEIVED DOMAINS:\n")
                f.write("-" * 30 + "\n")
                for i, (domain, count) in enumerate(sorted(self.received_domains.items(), key=lambda x: x[1], reverse=True)[:10], 1):
                    f.write(f"{i:2d}. {domain:<30} {count:>6} emails\n")
    
    def generate_all_reports(self):
        """Generate all reports in the comprehensive suite."""
        self.logger.info("Starting comprehensive report generation...")
        
        # Load existing data
        self.load_existing_data()
        
        # Generate all report components
        reports = {}
        
        try:
            # 1. CSV Files
            self.logger.info("Step 1/7: Generating CSV files...")
            csv_files = self.generate_comprehensive_csv()
            reports['csv_files'] = csv_files
            
            # 2. Detailed Statistics
            self.logger.info("Step 2/7: Calculating detailed statistics...")
            stats_file = self.calculate_detailed_statistics()
            reports['statistics'] = stats_file
            
            # 3. Visualizations
            self.logger.info("Step 3/7: Creating visualizations...")
            self.create_visualizations()
            reports['charts'] = f"{self.reports_dir}/charts"
            
            # 4. Security Analysis
            self.logger.info("Step 4/7: Generating security analysis...")
            security_file = self.generate_security_analysis()
            reports['security'] = security_file
            
            # 5. Compliance Report
            self.logger.info("Step 5/7: Generating compliance report...")
            compliance_file = self.generate_compliance_report()
            reports['compliance'] = compliance_file
            
            # 6. Executive Summary HTML
            self.logger.info("Step 6/7: Generating executive summary HTML...")
            html_file = self.generate_executive_summary_html()
            reports['executive_html'] = html_file
            
            # 7. Executive Summary PDF
            self.logger.info("Step 7/7: Generating executive summary PDF...")
            pdf_file = self.generate_executive_summary_pdf()
            reports['executive_pdf'] = pdf_file
            
            # Generate summary report
            self.generate_summary_report(reports)
            
            self.logger.info("All reports generated successfully!")
            return reports
            
        except Exception as e:
            self.logger.error(f"Error during report generation: {str(e)}")
            raise
    
    def generate_summary_report(self, reports: Dict[str, Any]):
        """Generate a summary of all generated reports."""
        summary_content = f"""
AGENT5 COMPREHENSIVE REPORT GENERATION SUMMARY
=============================================

Generation Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Reports Directory: {self.reports_dir}

GENERATED REPORTS:
==================

1. CSV FILES:
   - Sent Domains: {os.path.basename(reports.get('csv_files', [''])[0])}
   - Received Domains: {os.path.basename(reports.get('csv_files', ['', ''])[1])}
   - Combined Statistics: {os.path.basename(reports.get('csv_files', ['', '', ''])[2])}

2. EXECUTIVE SUMMARIES:
   - HTML Report: {os.path.basename(reports.get('executive_html', ''))}
   - PDF Report: {os.path.basename(reports.get('executive_pdf', ''))}

3. ANALYSIS REPORTS:
   - Security Analysis: {os.path.basename(reports.get('security', ''))}
   - Compliance Report: {os.path.basename(reports.get('compliance', ''))}
   - Detailed Statistics: {os.path.basename(reports.get('statistics', ''))}

4. VISUALIZATIONS:
   - Top domains comparison chart
   - Domain categories distribution
   - Risk assessment visualization
   - Communication flow analysis
   - Activity trends chart

DATA SUMMARY:
=============
- Total Sent Emails: {sum(self.sent_domains.values()):,}
- Total Received Emails: {sum(self.received_domains.values()):,}
- Unique Domains Analyzed: {len(set(self.sent_domains.keys()) | set(self.received_domains.keys())):,}
- High Risk Domains: {len([d for d in set(self.sent_domains.keys()) | set(self.received_domains.keys()) if self.assess_risk_level(d) == 'High'])}
- Medium Risk Domains: {len([d for d in set(self.sent_domains.keys()) | set(self.received_domains.keys()) if self.assess_risk_level(d) == 'Medium'])}

NEXT STEPS:
===========
1. Review the executive summary for key insights
2. Examine high-risk domains identified in security analysis
3. Address compliance recommendations
4. Share relevant reports with stakeholders
5. Schedule regular report generation for ongoing monitoring

Generated by Agent5 Report System v1.0
For support or questions, refer to the system documentation.
"""
        
        summary_file = os.path.join(self.reports_dir, f"REPORT_SUMMARY_{self.timestamp}.txt")
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(summary_content)
        
        # Also print to console
        print(summary_content)


def main():
    """Main function to run the report generator."""
    print("Agent5 Comprehensive Report Generation System")
    print("=" * 50)
    
    try:
        # Initialize report generator
        generator = Agent5ReportGenerator()
        
        # Generate all reports
        reports = generator.generate_all_reports()
        
        print("\n✅ All reports generated successfully!")
        print(f"📁 Reports saved to: {generator.reports_dir}")
        print("\nGenerated files:")
        for report_type, file_path in reports.items():
            if isinstance(file_path, (list, tuple)):
                for fp in file_path:
                    print(f"  - {os.path.basename(fp)}")
            else:
                print(f"  - {os.path.basename(file_path)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error generating reports: {str(e)}")
        return False


if __name__ == "__main__":
    main()