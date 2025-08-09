# Agent 6 - Master Orchestrator

A comprehensive orchestration system for coordinating multiple Microsoft 365 email domain extraction agents with parallel execution, real-time monitoring, failure handling, and complete workflow management.

## 🚀 Features

### Core Orchestration
- **Multi-Agent Coordination**: Manages and coordinates all extraction scripts
- **Parallel Execution**: Runs multiple extraction agents simultaneously  
- **Dependency Management**: Handles task dependencies and execution order
- **Resource Management**: Monitors and allocates CPU/memory resources
- **Priority Scheduling**: Executes critical tasks first

### Monitoring & Dashboard
- **Real-Time Dashboard**: Live progress updates every 5 seconds
- **System Metrics**: CPU, memory, and disk usage monitoring
- **Task Status Tracking**: Detailed status for each extraction task
- **Performance Analytics**: Execution time and throughput metrics

### Reliability & Recovery
- **Automatic Retry**: Configurable retry logic with multiple strategies
- **Failure Handling**: Graceful handling of agent failures
- **Timeout Management**: Prevents hung processes from blocking workflow
- **Resource Protection**: Prevents system overload

### Results Management
- **Data Aggregation**: Combines results from all extraction agents
- **Deduplication**: Removes duplicate domains across agents
- **Comprehensive Reporting**: Detailed extraction reports and statistics
- **Multiple Output Formats**: CSV files and executive summaries

## 📋 Prerequisites

### Required Files
- `agent6_orchestrator.py` - Main orchestrator script
- `azure_app_config.json` - Azure application configuration
- `launch_orchestrator.py` - Easy launcher script

### Recommended Files (Extraction Agents)
- `extract_comprehensive.py` - Comprehensive folder-based extraction
- `best_extraction.py` - Optimized parallel user extraction  
- `final_extraction.py` - Final comprehensive extraction
- `extract_with_oauth.py` - OAuth-based secure extraction
- `merge_domain_results.py` - Results merger

### Python Dependencies
```bash
pip install requests psutil
```

## ⚙️ Configuration

### Azure App Configuration
Create `azure_app_config.json`:
```json
{
  "tenant_id": "your-tenant-id-or-domain.com",
  "client_id": "your-azure-app-client-id",
  "client_secret": "your-azure-app-client-secret"
}
```

## 🎯 Quick Start

### Method 1: Using the Launcher (Recommended)
```bash
# Check setup and configuration
python launch_orchestrator.py --dry-run

# Standard launch with dashboard
python launch_orchestrator.py

# Custom configuration
python launch_orchestrator.py --workers 8 --config my_config.json

# Background mode without dashboard
python launch_orchestrator.py --no-dashboard
```

### Method 2: Direct Launch
```bash
python agent6_orchestrator.py
```

## 🎛️ Command Line Options

### Launcher Options
```bash
python launch_orchestrator.py [OPTIONS]

Options:
  --workers N           Number of worker threads (default: 4)
  --no-dashboard       Disable real-time dashboard
  --dry-run            Check setup and configuration only  
  --verbose            Enable verbose logging
  --config FILE        Path to Azure configuration file
  --help               Show help message
```

### Environment Variables
```bash
export ORCHESTRATOR_VERBOSE=1      # Enable verbose mode
export ORCHESTRATOR_NO_DASHBOARD=1 # Disable dashboard
export ORCHESTRATOR_WORKERS=8      # Set worker count
export ORCHESTRATOR_CONFIG=config.json # Set config file
```

## 📊 Dashboard Interface

The real-time dashboard shows:

```
================================================================================
🎯 EMAIL DOMAIN EXTRACTION - ORCHESTRATOR DASHBOARD  
================================================================================
⏱️  Runtime: 0:02:34
🕐 Started: 2025-08-09 15:30:00
📊 Progress: 75.0% (3/4 tasks)
✅ Completed: 3
🔄 Running: 1  
⏳ Pending: 0
❌ Failed: 0
⚡ Avg task time: 45.3s

🚨 Recent errors (0 total):

💻 System: CPU 45.2% | Memory 62.1%
================================================================================
```

## 📈 Execution Workflow

### 1. Initialization Phase
- Load configuration and validate setup
- Check system resources and dependencies  
- Initialize monitoring and dashboard systems
- Create comprehensive extraction plan

### 2. Task Planning Phase
- **Primary Extraction Tasks**: High-priority comprehensive extraction
  - `best_extraction.py` - Optimized parallel extraction
  - `extract_comprehensive.py` - Folder-based extraction
  
- **Secondary Extraction Tasks**: Backup/alternative methods
  - `final_extraction.py` - Final comprehensive pass
  - `extract_with_oauth.py` - OAuth-based extraction
  
- **Post-Processing Tasks**:
  - `merge_domain_results.py` - Merge and deduplicate results
  - Internal report generation

### 3. Parallel Execution Phase
- Execute tasks based on priority and dependencies
- Monitor resource usage and task progress
- Handle failures with automatic retry logic
- Aggregate results in real-time

### 4. Results Aggregation Phase
- Combine data from all successful extractions
- Remove duplicates and normalize domain names
- Generate comprehensive reports and statistics
- Create final CSV files and executive summaries

## 📁 Output Files

The orchestrator generates several types of output files:

### CSV Data Files
- `orchestrator_sent_domains_YYYYMMDD_HHMMSS.csv` - Aggregated sent domains
- `orchestrator_received_domains_YYYYMMDD_HHMMSS.csv` - Aggregated received domains
- `merged_*_domains_YYYYMMDD_HHMMSS.csv` - Merged results from individual agents

### Report Files  
- `orchestrator_report_YYYYMMDD_HHMMSS.txt` - Comprehensive execution report
- `orchestrator_YYYYMMDD_HHMMSS.log` - Detailed execution log

### CSV File Format
```csv
rank,domain,count,category
1,example.com,1250,Business
2,gmail.com,950,Public Email
3,microsoft.com,780,Microsoft
```

## 🔧 Customization

### Adding New Extraction Agents
```python
# In agent6_orchestrator.py, add to _initialize_agents():
'my_custom_extractor': {
    'script': 'my_extraction_script.py',
    'description': 'Custom extraction method',
    'priority': Priority.NORMAL,
    'timeout': 300,
    'resource_requirements': {'cpu_percent': 10.0, 'memory_percent': 5.0}
}
```

### Configuring Resource Limits
```python
# Adjust resource manager settings
resource_manager = ResourceManager(
    max_cpu_percent=70.0,    # Maximum CPU usage
    max_memory_percent=80.0  # Maximum memory usage
)
```

### Custom Retry Strategies
```python
# Add custom retry strategy to RetryManager
def custom_backoff(self, task: Task) -> float:
    return task.retry_count * 5  # 5 second linear backoff

self.retry_strategies['custom'] = custom_backoff
```

## 🐛 Troubleshooting

### Common Issues

#### Authentication Failures
```bash
# Check Azure configuration
python -c "import json; print(json.load(open('azure_app_config.json')))"

# Test authentication separately
python extract_comprehensive.py
```

#### Resource Exhaustion
```bash
# Monitor system resources
python -c "import psutil; print(f'CPU: {psutil.cpu_percent()}%, Memory: {psutil.virtual_memory().percent}%')"

# Reduce worker count
python launch_orchestrator.py --workers 2
```

#### Missing Dependencies
```bash
# Install required packages
pip install requests psutil

# Check for missing modules
python launch_orchestrator.py --dry-run
```

#### Script Not Found Errors
```bash
# Check for extraction scripts
ls -la *extract*.py *best*.py

# Run with minimal agents only
# Edit agent6_orchestrator.py and comment out missing scripts
```

### Log Analysis
```bash
# View recent orchestrator logs
ls -la orchestrator_*.log | tail -5

# Monitor live execution
tail -f orchestrator_$(date +%Y%m%d_*)*.log
```

## 📊 Performance Optimization

### Optimal Configuration
```bash
# For small organizations (<500 users)
python launch_orchestrator.py --workers 4

# For medium organizations (500-2000 users)  
python launch_orchestrator.py --workers 6

# For large organizations (2000+ users)
python launch_orchestrator.py --workers 8
```

### Resource Planning
- **CPU**: Each worker uses ~10-25% CPU during active extraction
- **Memory**: ~50-200MB per worker depending on data volume
- **Network**: Moderate API calls to Microsoft Graph
- **Disk**: Temporary CSV files, logs, and final reports

### Speed Optimization Tips
1. **Increase Worker Count**: More parallel execution (limited by system resources)
2. **SSD Storage**: Faster file I/O for large result sets
3. **Stable Network**: Reliable connection to Microsoft Graph API
4. **Adequate RAM**: Prevents swapping during large data processing

## 🔒 Security Considerations

### Credential Protection
- Store Azure credentials securely in `azure_app_config.json`
- Use Azure Key Vault for production deployments
- Rotate client secrets regularly
- Limit Azure app permissions to minimum required

### Data Privacy
- Results contain email domain information only (no email content)
- All processing happens locally on your system
- No data transmitted to external services (except Microsoft Graph API)
- CSV files may contain business intelligence - secure appropriately

### Network Security
- All API calls use HTTPS encryption
- OAuth tokens are temporary and stored in memory only
- Consider firewall rules for Microsoft Graph endpoints

## 📞 Support & Monitoring

### Health Checks
```bash
# Basic health check
python launch_orchestrator.py --dry-run

# Resource monitoring
python -c "
import psutil
print(f'CPU: {psutil.cpu_percent()}%')
print(f'Memory: {psutil.virtual_memory().percent}%')
print(f'Disk: {psutil.disk_usage(\"/\").percent}%')
"
```

### Performance Monitoring
The orchestrator provides built-in performance metrics:
- Task execution times
- Resource utilization
- Success/failure rates  
- Throughput statistics
- Agent performance comparison

### Alerting Integration
For production use, integrate with monitoring systems:
```python
# Example Slack webhook integration
import requests
webhook_url = "https://hooks.slack.com/your-webhook"
requests.post(webhook_url, json={"text": f"Extraction completed: {total_domains} domains"})
```

---

## 🎯 Example Complete Workflow

```bash
# 1. Setup and validation
python launch_orchestrator.py --dry-run

# 2. Start extraction with dashboard
python launch_orchestrator.py --workers 6

# 3. Monitor progress (dashboard updates automatically)
# Watch for completion in dashboard

# 4. Review results
ls -la orchestrator_*_*.csv
cat orchestrator_report_*.txt

# 5. Process results further if needed
python merge_domain_results.py additional_merge.csv orchestrator_*.csv
```

This comprehensive orchestrator provides enterprise-grade reliability and monitoring for large-scale email domain extraction operations.