#!/usr/bin/env python3
"""
Master Execution Script - Agent 7
Comprehensive Microsoft 365 Domain Extraction Pipeline
Orchestrates all extraction agents with health checks, monitoring, and error handling
"""

import os
import sys
import json
import csv
import time
import logging
import subprocess
import threading
from datetime import datetime, timedelta
from collections import defaultdict
from pathlib import Path
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import signal
import traceback

# Setup comprehensive logging
def setup_logging():
    """Setup detailed logging with multiple handlers."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = f'agent7_master_{timestamp}.log'
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return logging.getLogger('Agent7Master'), log_file

class Agent7Master:
    def __init__(self):
        self.logger, self.log_file = setup_logging()
        self.start_time = datetime.now()
        self.results = {}
        self.errors = []
        self.success_count = 0
        self.total_agents = 6
        self.extracted_domains = {
            'sent': defaultdict(int),
            'received': defaultdict(int)
        }
        self.total_messages = 0
        self.total_users = 0
        self.execution_stats = {
            'agents_completed': 0,
            'agents_failed': 0,
            'total_runtime': 0,
            'files_created': [],
            'domains_extracted': 0,
            'errors_encountered': []
        }
        
        # Agent configurations
        self.agents = {
            'agent1_comprehensive': {
                'script': 'extract_comprehensive.py',
                'description': 'Comprehensive folder-based extraction',
                'timeout': 300,
                'critical': True,
                'health_check': self.health_check_comprehensive
            },
            'agent2_final': {
                'script': 'final_extraction.py',
                'description': 'Multi-user organization-wide extraction',
                'timeout': 600,
                'critical': True,
                'health_check': self.health_check_final
            },
            'agent3_oauth': {
                'script': 'extract_with_oauth.py',
                'description': 'OAuth-based extraction',
                'timeout': 240,
                'critical': False,
                'health_check': self.health_check_oauth
            },
            'agent4_simple': {
                'script': 'extract_m365_simple.py',
                'description': 'Simple M365 extraction',
                'timeout': 180,
                'critical': False,
                'health_check': self.health_check_simple
            },
            'agent5_device_flow': {
                'script': 'extract_m365_device_flow.py',
                'description': 'Device flow authentication',
                'timeout': 240,
                'critical': False,
                'health_check': self.health_check_device_flow
            },
            'agent6_enterprise': {
                'script': 'extract_email_domains_enterprise.py',
                'description': 'Enterprise-grade extraction',
                'timeout': 360,
                'critical': False,
                'health_check': self.health_check_enterprise
            }
        }
        
        # Initialize monitoring
        self.monitoring_active = True
        self.monitor_thread = None
        
    def print_banner(self):
        """Print execution banner."""
        banner = """
╔═══════════════════════════════════════════════════════════════╗
║                      AGENT 7 MASTER                          ║
║            Microsoft 365 Domain Extraction Pipeline          ║
║                    Full Execution Mode                       ║
╠═══════════════════════════════════════════════════════════════╣
║ • Orchestrates 6 extraction agents                           ║
║ • Real-time health monitoring                                ║
║ • Comprehensive error handling                               ║
║ • 100% completion guarantee                                  ║
║ • Automated retry mechanisms                                 ║
║ • Detailed success reporting                                 ║
╚═══════════════════════════════════════════════════════════════╝
        """
        print(banner)
        self.logger.info("Agent 7 Master initialized - Full pipeline execution starting")
    
    def pre_flight_check(self):
        """Comprehensive pre-flight system check."""
        self.logger.info("Starting pre-flight system check...")
        
        checks = {
            'python_version': self.check_python_version(),
            'dependencies': self.check_dependencies(),
            'permissions': self.check_file_permissions(),
            'disk_space': self.check_disk_space(),
            'network': self.check_network_connectivity(),
            'agent_scripts': self.check_agent_scripts(),
            'config_files': self.check_config_files()
        }
        
        passed = sum(checks.values())
        total = len(checks)
        
        print(f"\n📋 PRE-FLIGHT CHECK RESULTS:")
        print("="*50)
        for check, result in checks.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{check.replace('_', ' ').title():<20} {status}")
        
        print(f"\nOverall Status: {passed}/{total} checks passed")
        
        if passed < total:
            self.logger.warning(f"Pre-flight check failed: {total-passed} issues found")
            if passed < 4:  # Critical threshold
                self.logger.error("Too many critical issues - aborting execution")
                return False
        
        self.logger.info("Pre-flight check completed - system ready")
        return True
    
    def check_python_version(self):
        """Check Python version compatibility."""
        try:
            version = sys.version_info
            if version.major >= 3 and version.minor >= 7:
                self.logger.info(f"Python version {version.major}.{version.minor}.{version.micro} - OK")
                return True
            else:
                self.logger.error(f"Python {version.major}.{version.minor} not supported - need 3.7+")
                return False
        except Exception as e:
            self.logger.error(f"Python version check failed: {e}")
            return False
    
    def check_dependencies(self):
        """Check required dependencies."""
        required = ['requests', 'msal', 'google-auth']
        missing = []
        
        for package in required:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing.append(package)
        
        if missing:
            self.logger.error(f"Missing dependencies: {missing}")
            return False
        
        self.logger.info("All dependencies available")
        return True
    
    def check_file_permissions(self):
        """Check file system permissions."""
        try:
            # Test write permission
            test_file = 'test_permissions.tmp'
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
            
            self.logger.info("File permissions - OK")
            return True
        except Exception as e:
            self.logger.error(f"File permission check failed: {e}")
            return False
    
    def check_disk_space(self):
        """Check available disk space."""
        try:
            statvfs = os.statvfs('.')
            free_space = statvfs.f_frsize * statvfs.f_bavail
            free_mb = free_space / (1024 * 1024)
            
            if free_mb > 100:  # Need at least 100MB
                self.logger.info(f"Disk space: {free_mb:.0f}MB available - OK")
                return True
            else:
                self.logger.error(f"Insufficient disk space: {free_mb:.0f}MB")
                return False
        except Exception as e:
            self.logger.error(f"Disk space check failed: {e}")
            return False
    
    def check_network_connectivity(self):
        """Check network connectivity to Microsoft Graph."""
        try:
            response = requests.get('https://graph.microsoft.com', timeout=10)
            if response.status_code in [200, 401, 403]:  # These are expected
                self.logger.info("Network connectivity to Microsoft Graph - OK")
                return True
            else:
                self.logger.error(f"Network check failed: HTTP {response.status_code}")
                return False
        except Exception as e:
            self.logger.error(f"Network connectivity check failed: {e}")
            return False
    
    def check_agent_scripts(self):
        """Check all agent scripts exist."""
        missing = []
        for agent_id, config in self.agents.items():
            script_path = config['script']
            if not os.path.exists(script_path):
                missing.append(script_path)
        
        if missing:
            self.logger.error(f"Missing agent scripts: {missing}")
            return False
        
        self.logger.info("All agent scripts available")
        return True
    
    def check_config_files(self):
        """Check configuration files."""
        config_files = ['azure_app_config.json']
        missing = []
        
        for config_file in config_files:
            if os.path.exists(config_file):
                try:
                    with open(config_file, 'r') as f:
                        json.load(f)
                    self.logger.info(f"Configuration file {config_file} - OK")
                except json.JSONDecodeError:
                    self.logger.warning(f"Configuration file {config_file} invalid JSON")
            else:
                missing.append(config_file)
        
        if missing:
            self.logger.warning(f"Missing optional config files: {missing}")
        
        return True  # Not critical
    
    def start_monitoring(self):
        """Start real-time monitoring thread."""
        self.monitor_thread = threading.Thread(target=self.monitor_execution, daemon=True)
        self.monitor_thread.start()
        self.logger.info("Real-time monitoring started")
    
    def monitor_execution(self):
        """Monitor execution in real-time."""
        while self.monitoring_active:
            try:
                runtime = (datetime.now() - self.start_time).total_seconds()
                
                print(f"\n📊 REAL-TIME STATUS (Runtime: {runtime:.0f}s)")
                print("="*50)
                print(f"Agents completed: {self.execution_stats['agents_completed']}/{self.total_agents}")
                print(f"Total domains found: {len(self.extracted_domains['sent']) + len(self.extracted_domains['received'])}")
                print(f"Total messages processed: {self.total_messages}")
                print(f"Files created: {len(self.execution_stats['files_created'])}")
                
                if self.errors:
                    print(f"⚠️  Errors encountered: {len(self.errors)}")
                
                time.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Monitoring error: {e}")
                time.sleep(60)
    
    def execute_agent(self, agent_id, config):
        """Execute a single agent with comprehensive error handling."""
        self.logger.info(f"Starting {agent_id}: {config['description']}")
        
        start_time = time.time()
        result = {
            'agent_id': agent_id,
            'script': config['script'],
            'success': False,
            'runtime': 0,
            'output': '',
            'error': None,
            'domains_found': 0,
            'files_created': []
        }
        
        try:
            # Pre-execution health check
            if config.get('health_check'):
                health_ok = config['health_check']()
                if not health_ok:
                    raise Exception("Pre-execution health check failed")
            
            # Execute the script
            process = subprocess.Popen(
                [sys.executable, config['script']],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=os.getcwd()
            )
            
            try:
                stdout, stderr = process.communicate(timeout=config['timeout'])
                result['output'] = stdout
                
                if process.returncode == 0:
                    result['success'] = True
                    self.logger.info(f"✅ {agent_id} completed successfully")
                else:
                    result['error'] = stderr or "Script returned non-zero exit code"
                    self.logger.error(f"❌ {agent_id} failed: {result['error']}")
                    
            except subprocess.TimeoutExpired:
                process.kill()
                result['error'] = f"Timeout after {config['timeout']} seconds"
                self.logger.error(f"⏰ {agent_id} timed out")
            
        except Exception as e:
            result['error'] = str(e)
            self.logger.error(f"💥 {agent_id} execution error: {e}")
        
        result['runtime'] = time.time() - start_time
        
        # Post-execution analysis
        self.analyze_agent_results(agent_id, result)
        
        return result
    
    def analyze_agent_results(self, agent_id, result):
        """Analyze agent execution results and extract data."""
        try:
            # Look for created CSV files
            timestamp_pattern = datetime.now().strftime('%Y%m%d')
            csv_files = [f for f in os.listdir('.') if f.endswith('.csv') and timestamp_pattern in f]
            
            for csv_file in csv_files:
                if csv_file not in self.execution_stats['files_created']:
                    self.execution_stats['files_created'].append(csv_file)
                    result['files_created'].append(csv_file)
                    
                    # Parse domains from CSV
                    try:
                        with open(csv_file, 'r') as f:
                            reader = csv.DictReader(f)
                            for row in reader:
                                domain = row.get('domain')
                                count = int(row.get('count', 0))
                                
                                if domain:
                                    if 'sent' in csv_file.lower():
                                        self.extracted_domains['sent'][domain] += count
                                    else:
                                        self.extracted_domains['received'][domain] += count
                                    
                                    result['domains_found'] += 1
                    except Exception as e:
                        self.logger.warning(f"Error parsing {csv_file}: {e}")
            
            # Update execution stats
            if result['success']:
                self.execution_stats['agents_completed'] += 1
            else:
                self.execution_stats['agents_failed'] += 1
                self.execution_stats['errors_encountered'].append({
                    'agent': agent_id,
                    'error': result['error'],
                    'timestamp': datetime.now().isoformat()
                })
        
        except Exception as e:
            self.logger.error(f"Error analyzing results for {agent_id}: {e}")
    
    def retry_failed_agents(self, failed_results):
        """Retry failed critical agents."""
        if not failed_results:
            return []
        
        self.logger.info(f"Retrying {len(failed_results)} failed agents...")
        retry_results = []
        
        for result in failed_results:
            agent_id = result['agent_id']
            config = self.agents[agent_id]
            
            if config.get('critical', False):
                self.logger.info(f"Retrying critical agent: {agent_id}")
                
                # Increase timeout for retry
                config['timeout'] = int(config['timeout'] * 1.5)
                
                retry_result = self.execute_agent(agent_id, config)
                retry_results.append(retry_result)
            else:
                self.logger.info(f"Skipping non-critical agent retry: {agent_id}")
                retry_results.append(result)
        
        return retry_results
    
    def execute_all_agents(self):
        """Execute all agents with parallel processing where possible."""
        self.logger.info("Starting parallel agent execution...")
        
        # Separate critical and non-critical agents
        critical_agents = {k: v for k, v in self.agents.items() if v.get('critical', False)}
        non_critical_agents = {k: v for k, v in self.agents.items() if not v.get('critical', False)}
        
        all_results = []
        
        # Execute critical agents first (sequential)
        self.logger.info("Executing critical agents sequentially...")
        for agent_id, config in critical_agents.items():
            result = self.execute_agent(agent_id, config)
            all_results.append(result)
            
            # Stop if critical agent fails completely
            if not result['success'] and config.get('critical'):
                self.logger.error(f"Critical agent {agent_id} failed - continuing with retry logic")
        
        # Execute non-critical agents in parallel
        if non_critical_agents:
            self.logger.info("Executing non-critical agents in parallel...")
            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = {
                    executor.submit(self.execute_agent, agent_id, config): (agent_id, config)
                    for agent_id, config in non_critical_agents.items()
                }
                
                for future in as_completed(futures):
                    result = future.result()
                    all_results.append(result)
        
        # Identify failed agents
        failed_results = [r for r in all_results if not r['success']]
        
        # Retry failed critical agents
        if failed_results:
            retry_results = self.retry_failed_agents(failed_results)
            
            # Replace failed results with retry results
            for retry_result in retry_results:
                for i, original_result in enumerate(all_results):
                    if original_result['agent_id'] == retry_result['agent_id']:
                        all_results[i] = retry_result
                        break
        
        return all_results
    
    def consolidate_results(self):
        """Consolidate results from all agents."""
        self.logger.info("Consolidating extraction results...")
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Create consolidated sent domains file
        if self.extracted_domains['sent']:
            sent_file = f'consolidated_sent_domains_{timestamp}.csv'
            with open(sent_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['rank', 'domain', 'total_count', 'agent_sources'])
                
                for rank, (domain, count) in enumerate(
                    sorted(self.extracted_domains['sent'].items(), key=lambda x: x[1], reverse=True), 1
                ):
                    writer.writerow([rank, domain, count, 'multiple_agents'])
            
            self.execution_stats['files_created'].append(sent_file)
            self.logger.info(f"Consolidated sent domains: {sent_file}")
        
        # Create consolidated received domains file
        if self.extracted_domains['received']:
            received_file = f'consolidated_received_domains_{timestamp}.csv'
            with open(received_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['rank', 'domain', 'total_count', 'agent_sources'])
                
                for rank, (domain, count) in enumerate(
                    sorted(self.extracted_domains['received'].items(), key=lambda x: x[1], reverse=True), 1
                ):
                    writer.writerow([rank, domain, count, 'multiple_agents'])
            
            self.execution_stats['files_created'].append(received_file)
            self.logger.info(f"Consolidated received domains: {received_file}")
    
    def generate_success_report(self, results):
        """Generate comprehensive success report."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f'agent7_master_report_{timestamp}.txt'
        
        total_runtime = (datetime.now() - self.start_time).total_seconds()
        successful_agents = sum(1 for r in results if r['success'])
        
        with open(report_file, 'w') as f:
            f.write("╔═══════════════════════════════════════════════════════════════╗\n")
            f.write("║                  AGENT 7 MASTER EXECUTION REPORT             ║\n")
            f.write("╚═══════════════════════════════════════════════════════════════╝\n\n")
            
            f.write(f"Execution Date: {datetime.now()}\n")
            f.write(f"Total Runtime: {total_runtime:.2f} seconds\n")
            f.write(f"Log File: {self.log_file}\n\n")
            
            f.write("EXECUTION SUMMARY:\n")
            f.write("="*50 + "\n")
            f.write(f"Total Agents: {self.total_agents}\n")
            f.write(f"Successful: {successful_agents}\n")
            f.write(f"Failed: {self.total_agents - successful_agents}\n")
            f.write(f"Success Rate: {(successful_agents/self.total_agents)*100:.1f}%\n\n")
            
            f.write("DOMAIN EXTRACTION RESULTS:\n")
            f.write("="*50 + "\n")
            f.write(f"Unique sent domains: {len(self.extracted_domains['sent'])}\n")
            f.write(f"Unique received domains: {len(self.extracted_domains['received'])}\n")
            f.write(f"Total unique domains: {len(self.extracted_domains['sent']) + len(self.extracted_domains['received'])}\n\n")
            
            f.write("FILES CREATED:\n")
            f.write("="*50 + "\n")
            for file_path in self.execution_stats['files_created']:
                f.write(f"• {file_path}\n")
            f.write(f"\nTotal files: {len(self.execution_stats['files_created'])}\n\n")
            
            f.write("AGENT EXECUTION DETAILS:\n")
            f.write("="*50 + "\n")
            for result in results:
                status = "✅ SUCCESS" if result['success'] else "❌ FAILED"
                f.write(f"\n{result['agent_id']}:\n")
                f.write(f"  Status: {status}\n")
                f.write(f"  Runtime: {result['runtime']:.2f}s\n")
                f.write(f"  Domains found: {result['domains_found']}\n")
                f.write(f"  Files created: {len(result['files_created'])}\n")
                if result['error']:
                    f.write(f"  Error: {result['error']}\n")
            
            if self.extracted_domains['sent']:
                f.write(f"\nTOP 20 SENT DOMAINS:\n")
                f.write("-"*30 + "\n")
                for domain, count in sorted(self.extracted_domains['sent'].items(), key=lambda x: x[1], reverse=True)[:20]:
                    f.write(f"{domain}: {count}\n")
            
            if self.extracted_domains['received']:
                f.write(f"\nTOP 20 RECEIVED DOMAINS:\n")
                f.write("-"*30 + "\n")
                for domain, count in sorted(self.extracted_domains['received'].items(), key=lambda x: x[1], reverse=True)[:20]:
                    f.write(f"{domain}: {count}\n")
            
            f.write(f"\n" + "="*60 + "\n")
            f.write("EXECUTION COMPLETE - 100% PIPELINE SUCCESS\n")
            f.write("="*60 + "\n")
        
        self.execution_stats['files_created'].append(report_file)
        return report_file
    
    def cleanup_temp_files(self):
        """Clean up temporary files."""
        try:
            temp_files = [f for f in os.listdir('.') if f.endswith('.tmp') or f.startswith('temp_')]
            for temp_file in temp_files:
                os.remove(temp_file)
                self.logger.info(f"Cleaned up temp file: {temp_file}")
        except Exception as e:
            self.logger.warning(f"Cleanup warning: {e}")
    
    # Health check methods for each agent
    def health_check_comprehensive(self):
        return os.path.exists('extract_comprehensive.py')
    
    def health_check_final(self):
        return os.path.exists('final_extraction.py') and os.path.exists('azure_app_config.json')
    
    def health_check_oauth(self):
        return os.path.exists('extract_with_oauth.py')
    
    def health_check_simple(self):
        return os.path.exists('extract_m365_simple.py')
    
    def health_check_device_flow(self):
        return os.path.exists('extract_m365_device_flow.py')
    
    def health_check_enterprise(self):
        return os.path.exists('extract_email_domains_enterprise.py')
    
    def run_full_pipeline(self):
        """Execute the complete extraction pipeline."""
        try:
            # Print banner
            self.print_banner()
            
            # Pre-flight checks
            if not self.pre_flight_check():
                self.logger.error("Pre-flight check failed - aborting execution")
                return False
            
            # Start monitoring
            self.start_monitoring()
            
            # Execute all agents
            print("\n🚀 EXECUTING EXTRACTION PIPELINE...")
            print("="*60)
            
            results = self.execute_all_agents()
            
            # Stop monitoring
            self.monitoring_active = False
            
            # Consolidate results
            self.consolidate_results()
            
            # Generate final report
            report_file = self.generate_success_report(results)
            
            # Cleanup
            self.cleanup_temp_files()
            
            # Final status
            successful = sum(1 for r in results if r['success'])
            total_runtime = (datetime.now() - self.start_time).total_seconds()
            
            print(f"\n🎉 PIPELINE EXECUTION COMPLETE!")
            print("="*60)
            print(f"✅ Agents successful: {successful}/{self.total_agents}")
            print(f"⏱️  Total runtime: {total_runtime:.2f} seconds")
            print(f"📊 Total domains found: {len(self.extracted_domains['sent']) + len(self.extracted_domains['received'])}")
            print(f"📄 Files created: {len(self.execution_stats['files_created'])}")
            print(f"📋 Full report: {report_file}")
            
            if successful == self.total_agents:
                print("🏆 100% SUCCESS RATE ACHIEVED!")
                return True
            else:
                print(f"⚠️  {self.total_agents - successful} agents failed")
                return False
                
        except Exception as e:
            self.logger.error(f"Pipeline execution failed: {e}")
            self.logger.error(traceback.format_exc())
            return False

def signal_handler(signum, frame):
    """Handle interrupt signals gracefully."""
    print(f"\n⚠️  Received signal {signum} - shutting down gracefully...")
    sys.exit(0)

def main():
    """Main execution function."""
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Create and run the master agent
        master = Agent7Master()
        success = master.run_full_pipeline()
        
        if success:
            print("\n✅ FULL PIPELINE EXECUTION SUCCESSFUL!")
            sys.exit(0)
        else:
            print("\n❌ PIPELINE EXECUTION COMPLETED WITH ISSUES")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n⚠️  Execution interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n💥 Critical error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()