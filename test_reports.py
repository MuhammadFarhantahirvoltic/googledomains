#!/usr/bin/env python3
"""
Test script for Agent5 Report Generation System
Demonstrates all reporting capabilities with sample data
"""

import os
import sys
from datetime import datetime
import csv
from agent5_reports import Agent5ReportGenerator

def create_sample_data():
    """Create sample domain data for testing."""
    print("Creating sample data for testing...")
    
    # Sample received domains data
    received_data = [
        ('microsoft.com', 25),
        ('google.com', 18),
        ('github.com', 12),
        ('stackoverflow.com', 8),
        ('linkedin.com', 7),
        ('salesforce.com', 5),
        ('amazon.com', 4),
        ('apple.com', 3),
        ('oracle.com', 3),
        ('adobe.com', 2),
        ('suspicious-temp-domain.com', 1),  # High risk example
        ('unknown-foreign-site.ru', 1),     # Medium risk example
    ]
    
    # Sample sent domains data
    sent_data = [
        ('clients.businesspartner.com', 15),
        ('vendor.supplier.net', 12),
        ('customer.enterprise.org', 10),
        ('partner.corporation.com', 8),
        ('gmail.com', 5),  # Personal email usage
        ('yahoo.com', 3),
        ('hotmail.com', 2),
    ]
    
    # Create CSV files
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Received domains CSV
    received_file = f"sample_received_domains_{timestamp}.csv"
    with open(received_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['domain', 'count'])
        writer.writerows(received_data)
    
    # Sent domains CSV
    sent_file = f"sample_sent_domains_{timestamp}.csv"
    with open(sent_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['domain', 'count'])
        writer.writerows(sent_data)
    
    # Sample extraction report
    report_file = f"sample_extraction_report_{timestamp}.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("""============================================================
COMPREHENSIVE DOMAIN EXTRACTION REPORT
============================================================

Organization: test-organization.com
Date: 2025-08-09 12:00:00
Total messages processed: 150

TOP 50 DOMAINS YOU SEND TO:
----------------------------------------
  1. clients.businesspartner.com         15 emails
  2. vendor.supplier.net                 12 emails
  3. customer.enterprise.org             10 emails

TOP 50 DOMAINS SENDING TO YOU:
----------------------------------------
  1. microsoft.com                       25 emails
  2. google.com                          18 emails
  3. github.com                          12 emails
""")
    
    print(f"Sample data created:")
    print(f"  - {received_file}")
    print(f"  - {sent_file}")
    print(f"  - {report_file}")
    
    return received_file, sent_file, report_file

def test_individual_features():
    """Test individual features of the report generator."""
    print("\n" + "="*60)
    print("TESTING INDIVIDUAL FEATURES")
    print("="*60)
    
    # Create sample data
    sample_files = create_sample_data()
    
    # Initialize generator
    generator = Agent5ReportGenerator()
    
    try:
        # Load the sample data
        print("\n1. Testing data loading...")
        generator.load_existing_data()
        print(f"   ✅ Loaded {len(generator.received_domains)} received domains")
        print(f"   ✅ Loaded {len(generator.sent_domains)} sent domains")
        
        # Test domain categorization
        print("\n2. Testing domain categorization...")
        test_domains = ['microsoft.com', 'gmail.com', 'suspicious-temp-domain.com', 'company.corp']
        for domain in test_domains:
            category = generator.categorize_domain(domain)
            risk = generator.assess_risk_level(domain)
            print(f"   {domain}: {category} (Risk: {risk})")
        
        # Test CSV generation
        print("\n3. Testing CSV generation...")
        csv_files = generator.generate_comprehensive_csv()
        for csv_file in csv_files:
            print(f"   ✅ Generated: {os.path.basename(csv_file)}")
        
        # Test statistics calculation
        print("\n4. Testing statistics calculation...")
        stats_file = generator.calculate_detailed_statistics()
        print(f"   ✅ Generated: {os.path.basename(stats_file)}")
        
        # Test security analysis
        print("\n5. Testing security analysis...")
        security_file = generator.generate_security_analysis()
        print(f"   ✅ Generated: {os.path.basename(security_file)}")
        
        # Test compliance report
        print("\n6. Testing compliance report...")
        compliance_file = generator.generate_compliance_report()
        print(f"   ✅ Generated: {os.path.basename(compliance_file)}")
        
        # Test HTML report
        print("\n7. Testing HTML report generation...")
        html_file = generator.generate_executive_summary_html()
        print(f"   ✅ Generated: {os.path.basename(html_file)}")
        
        # Test visualizations
        print("\n8. Testing visualizations...")
        try:
            generator.create_visualizations()
            print("   ✅ All charts generated successfully")
        except ImportError as e:
            print(f"   ⚠️  Visualization libraries not installed: {e}")
            print("   💡 Install with: pip install matplotlib seaborn")
        
        print(f"\n✅ Individual feature testing completed!")
        print(f"📁 Test reports saved to: {generator.reports_dir}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during individual feature testing: {str(e)}")
        return False
    
    finally:
        # Clean up sample files
        for file in sample_files:
            try:
                os.remove(file)
            except:
                pass

def test_full_report_generation():
    """Test the complete report generation process."""
    print("\n" + "="*60)
    print("TESTING COMPLETE REPORT GENERATION")
    print("="*60)
    
    # Create sample data
    sample_files = create_sample_data()
    
    try:
        # Initialize generator
        generator = Agent5ReportGenerator()
        
        # Generate all reports
        print("\nRunning complete report generation...")
        reports = generator.generate_all_reports()
        
        print("\n✅ Complete report generation test passed!")
        print("Generated reports:")
        for report_type, file_info in reports.items():
            if isinstance(file_info, (list, tuple)):
                for file_path in file_info:
                    print(f"  - {report_type}: {os.path.basename(file_path)}")
            else:
                print(f"  - {report_type}: {os.path.basename(file_info)}")
        
        print(f"\n📁 All reports available in: {generator.reports_dir}")
        return True
        
    except Exception as e:
        print(f"❌ Error during complete report generation: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Clean up sample files
        for file in sample_files:
            try:
                os.remove(file)
            except:
                pass

def check_dependencies():
    """Check if all required dependencies are available."""
    print("Checking dependencies...")
    
    required_packages = [
        ('pandas', 'Data processing'),
        ('matplotlib', 'Chart generation'),
        ('numpy', 'Numerical operations')
    ]
    
    optional_packages = [
        ('seaborn', 'Statistical visualizations'),
        ('jinja2', 'HTML templating'),
        ('reportlab', 'PDF generation'),
        ('pdfkit', 'HTML to PDF conversion')
    ]
    
    missing_required = []
    missing_optional = []
    
    for package, description in required_packages:
        try:
            __import__(package)
            print(f"  ✅ {package} - {description}")
        except ImportError:
            print(f"  ❌ {package} - {description} (REQUIRED)")
            missing_required.append(package)
    
    for package, description in optional_packages:
        try:
            __import__(package)
            print(f"  ✅ {package} - {description}")
        except ImportError:
            print(f"  ⚠️  {package} - {description} (Optional)")
            missing_optional.append(package)
    
    if missing_required:
        print(f"\n❌ Missing required packages: {', '.join(missing_required)}")
        print("Install with: pip install -r requirements_reports.txt")
        return False
    
    if missing_optional:
        print(f"\n⚠️  Missing optional packages: {', '.join(missing_optional)}")
        print("Some features may be limited. Install with: pip install -r requirements_reports.txt")
    
    print("\n✅ Dependency check completed!")
    return True

def main():
    """Main test function."""
    print("Agent5 Report System - Test Suite")
    print("=" * 50)
    
    # Check dependencies first
    if not check_dependencies():
        print("\nSome required dependencies are missing.")
        print("Please install them before running the report generator.")
        return False
    
    # Test individual features
    if not test_individual_features():
        print("\n❌ Individual feature tests failed!")
        return False
    
    # Test complete report generation
    if not test_full_report_generation():
        print("\n❌ Complete report generation test failed!")
        return False
    
    print("\n" + "="*60)
    print("🎉 ALL TESTS PASSED!")
    print("="*60)
    print("\nThe Agent5 Report System is working correctly.")
    print("You can now run 'python agent5_reports.py' to generate reports from your actual data.")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)