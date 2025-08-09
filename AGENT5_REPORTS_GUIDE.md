# Agent5 Comprehensive Report Generation System

## Overview

The Agent5 Report Generation System is a professional, enterprise-grade reporting solution designed to analyze domain communication patterns from Microsoft 365 email data. It produces comprehensive reports including CSV files, executive summaries, security analysis, compliance reports, and visualizations.

## Features

### 📊 **Comprehensive CSV Reports**
- **Sent Domains Report**: Detailed analysis of outbound email domains
- **Received Domains Report**: Comprehensive inbound email domain analysis  
- **Combined Statistics**: Unified view of all domain communications
- **Risk Assessment**: Each domain categorized by risk level
- **Domain Categories**: Automatic classification (Corporate, Personal, Marketing, etc.)

### 📈 **Professional Visualizations**
- **Top Domains Charts**: Bar charts showing most active domains
- **Category Distribution**: Pie charts showing domain type breakdown
- **Risk Assessment Visualization**: Security risk level analysis
- **Communication Flow**: Inbound vs outbound email patterns
- **Trends Analysis**: Time-based communication patterns

### 🛡️ **Security Analysis**
- **Risk Level Assessment**: Automatic categorization (High/Medium/Low)
- **Suspicious Pattern Detection**: Identifies potentially harmful domains
- **Security Recommendations**: Actionable security improvements
- **Threat Intelligence**: Analysis of communication patterns

### 📋 **Compliance Reporting**
- **Data Governance Analysis**: External vs internal communications
- **Regulatory Compliance**: GDPR, HIPAA considerations
- **Data Retention Insights**: Communication retention analysis
- **Compliance Recommendations**: Actionable compliance steps

### 📄 **Executive Summaries**
- **HTML Reports**: Professional, interactive web reports
- **PDF Reports**: Print-ready executive summaries
- **Key Metrics Dashboard**: High-level statistics
- **Management Insights**: Executive-level findings

## Installation

### 1. Install Dependencies

```bash
# Install required packages
pip install -r requirements_reports.txt
```

### 2. Verify Installation

```bash
# Test the system
python test_reports.py
```

## Usage

### Basic Usage

```python
from agent5_reports import Agent5ReportGenerator

# Initialize the report generator
generator = Agent5ReportGenerator()

# Generate all reports
reports = generator.generate_all_reports()
```

### Command Line Usage

```bash
# Generate complete report suite
python agent5_reports.py

# Run tests and examples
python test_reports.py
```

### Advanced Usage

```python
# Custom data directory
generator = Agent5ReportGenerator(data_dir="/path/to/domain/data")

# Generate specific report types
generator.load_existing_data()
generator.generate_comprehensive_csv()
generator.create_visualizations()
generator.generate_security_analysis()
```

## Report Types Generated

### 1. CSV Files
- `comprehensive_sent_domains_[timestamp].csv`
- `comprehensive_received_domains_[timestamp].csv`
- `domain_statistics_[timestamp].csv`

### 2. Executive Reports
- `executive_summary_[timestamp].html`
- `executive_summary_[timestamp].pdf`

### 3. Analysis Reports
- `security_analysis_[timestamp].json`
- `compliance_report_[timestamp].json`
- `detailed_statistics_[timestamp].json`

### 4. Visualizations
- `top_domains_chart_[timestamp].png`
- `domain_categories_[timestamp].png`
- `risk_assessment_[timestamp].png`
- `communication_flow_[timestamp].png`
- `trends_chart_[timestamp].png`

## Data Sources

The system automatically processes existing data files:

### Supported File Types
- **CSV files**: Any CSV with 'domain' and 'count' columns
- **Text reports**: Extraction reports from domain analysis tools
- **JSON files**: Structured domain data

### File Naming Patterns
- Files containing "received", "sent", or "domain" in the name
- Files with ".csv" extension for domain data
- Files with ".txt" extension for text reports

## Configuration

### Risk Assessment Configuration
Modify risk assessment rules by editing the `assess_risk_level()` method:

```python
def assess_risk_level(self, domain: str) -> str:
    # Add custom risk assessment logic
    if domain in your_blacklist:
        return 'High'
    # ... custom logic
```

### Domain Categorization
Customize domain categories in the `categorize_domain()` method:

```python
def categorize_domain(self, domain: str) -> str:
    # Add custom categorization rules
    if domain in your_vendors:
        return 'Vendor'
    # ... custom logic
```

## Output Structure

```
reports_[timestamp]/
├── comprehensive_sent_domains_[timestamp].csv
├── comprehensive_received_domains_[timestamp].csv
├── domain_statistics_[timestamp].csv
├── executive_summary_[timestamp].html
├── executive_summary_[timestamp].pdf
├── security_analysis_[timestamp].json
├── compliance_report_[timestamp].json
├── detailed_statistics_[timestamp].json
├── top_domains_chart_[timestamp].png
├── domain_categories_[timestamp].png
├── risk_assessment_[timestamp].png
├── communication_flow_[timestamp].png
├── trends_chart_[timestamp].png
├── report_generation_[timestamp].log
└── REPORT_SUMMARY_[timestamp].txt
```

## Security Features

### Risk Assessment Levels

**High Risk Domains**
- Temporary or disposable email domains
- Suspicious patterns in domain names
- Known malicious domains

**Medium Risk Domains**
- Unknown or new domains
- Domains with multiple subdomains
- Non-standard TLDs

**Low Risk Domains**
- Trusted corporate domains
- Major email providers
- Government and educational domains

### Security Recommendations
- Email security gateway implementation
- Advanced threat protection
- Domain allowlist/blocklist policies
- Regular security awareness training

## Compliance Features

### Data Governance
- External vs internal communication analysis
- Personal email provider usage detection
- International domain monitoring
- Data retention policy compliance

### Regulatory Compliance
- GDPR compliance considerations
- HIPAA requirements analysis
- Industry-specific regulations
- Data sharing policy recommendations

## Troubleshooting

### Common Issues

**Missing Dependencies**
```bash
pip install pandas matplotlib seaborn jinja2 numpy reportlab
```

**No Data Found**
- Ensure CSV files are in the correct format
- Check file naming conventions
- Verify data directory path

**PDF Generation Fails**
- Install wkhtmltopdf for PDF conversion
- System falls back to HTML reports automatically

**Permission Errors**
- Ensure write permissions to output directory
- Check file locks on existing reports

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

generator = Agent5ReportGenerator()
generator.generate_all_reports()
```

## Performance Considerations

### Large Datasets
- The system handles datasets with 100,000+ domains efficiently
- Memory usage scales linearly with domain count
- Processing time: ~1-5 minutes for typical datasets

### Optimization Tips
- Place data files in fast storage (SSD)
- Ensure adequate RAM for large datasets
- Use data_dir parameter for optimal file access

## API Reference

### Agent5ReportGenerator Class

#### `__init__(data_dir=None)`
Initialize the report generator with optional data directory.

#### `load_existing_data()`
Load existing CSV and text report files from the data directory.

#### `generate_comprehensive_csv()`
Generate detailed CSV reports for sent/received domains.

#### `create_visualizations()`
Create all chart visualizations.

#### `generate_security_analysis()`
Generate comprehensive security analysis report.

#### `generate_compliance_report()`
Generate compliance and governance report.

#### `generate_executive_summary_html()`
Generate HTML executive summary.

#### `generate_executive_summary_pdf()`
Generate PDF executive summary.

#### `generate_all_reports()`
Generate complete report suite.

## Examples

### Basic Report Generation
```python
# Simple usage
from agent5_reports import Agent5ReportGenerator

generator = Agent5ReportGenerator()
reports = generator.generate_all_reports()
print(f"Reports saved to: {generator.reports_dir}")
```

### Custom Analysis
```python
# Advanced usage with custom analysis
generator = Agent5ReportGenerator("/path/to/data")
generator.load_existing_data()

# Custom domain analysis
high_risk = [domain for domain in generator.received_domains.keys() 
             if generator.assess_risk_level(domain) == 'High']
print(f"High risk domains: {high_risk}")

# Generate specific reports
generator.generate_security_analysis()
generator.create_visualizations()
```

### Automated Reporting
```python
# Scheduled report generation
import schedule
import time

def generate_daily_reports():
    generator = Agent5RereportGenerator()
    generator.generate_all_reports()
    print("Daily reports generated successfully")

# Schedule daily reports at 9 AM
schedule.every().day.at("09:00").do(generate_daily_reports)

while True:
    schedule.run_pending()
    time.sleep(3600)  # Check every hour
```

## Support

### Getting Help
1. Check the troubleshooting section above
2. Review the log files in the reports directory
3. Run the test suite: `python test_reports.py`
4. Check system requirements and dependencies

### System Requirements
- **Python**: 3.7 or higher
- **RAM**: Minimum 4GB, recommended 8GB for large datasets
- **Storage**: 100MB+ free space for reports
- **OS**: Windows, macOS, or Linux

### Version Information
- **Version**: 1.0
- **Release Date**: August 2025
- **Compatibility**: Python 3.7+

---

**Agent5 Report System v1.0** - Professional Domain Analysis and Reporting Solution