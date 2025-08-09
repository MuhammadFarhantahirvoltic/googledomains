#!/usr/bin/env python3
"""
Agent 6 - Master Orchestrator
Comprehensive orchestration script that coordinates all extraction agents,
implements parallel execution, monitors progress, handles failures, and manages the complete workflow.

Author: Claude Code Assistant  
Date: 2025-08-09
"""

import json
import time
import threading
import queue
import logging
import asyncio
import subprocess
import os
import sys
from datetime import datetime, timedelta
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Any, Tuple
from enum import Enum
import csv
import psutil
import requests
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'orchestrator_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TaskStatus(Enum):
    """Task execution status"""
    PENDING = "pending"
    RUNNING = "running" 
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"

class Priority(Enum):
    """Task priority levels"""
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4

@dataclass
class Task:
    """Individual task definition"""
    id: str
    name: str
    agent_script: str
    args: List[str] = field(default_factory=list)
    kwargs: Dict[str, Any] = field(default_factory=dict)
    priority: Priority = Priority.NORMAL
    max_retries: int = 3
    timeout: int = 300  # 5 minutes default
    dependencies: List[str] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_count: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    resource_requirements: Dict[str, float] = field(default_factory=dict)

@dataclass
class SystemMetrics:
    """System resource metrics"""
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_io: Dict[str, int]
    timestamp: datetime

class ResourceManager:
    """Manages system resources and allocation"""
    
    def __init__(self, max_cpu_percent: float = 80.0, max_memory_percent: float = 85.0):
        self.max_cpu_percent = max_cpu_percent
        self.max_memory_percent = max_memory_percent
        self.active_tasks = {}
        self.metrics_history = deque(maxlen=100)
        self._lock = threading.Lock()
    
    def get_current_metrics(self) -> SystemMetrics:
        """Get current system metrics"""
        cpu = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent
        network = psutil.net_io_counters()._asdict()
        
        metrics = SystemMetrics(
            cpu_percent=cpu,
            memory_percent=memory,
            disk_percent=disk,
            network_io=network,
            timestamp=datetime.now()
        )
        
        self.metrics_history.append(metrics)
        return metrics
    
    def can_allocate_resources(self, task: Task) -> bool:
        """Check if resources can be allocated for a task"""
        metrics = self.get_current_metrics()
        
        required_cpu = task.resource_requirements.get('cpu_percent', 10.0)
        required_memory = task.resource_requirements.get('memory_percent', 5.0)
        
        if (metrics.cpu_percent + required_cpu > self.max_cpu_percent or
            metrics.memory_percent + required_memory > self.max_memory_percent):
            return False
        
        return True
    
    def allocate_task(self, task: Task) -> bool:
        """Allocate resources for a task"""
        with self._lock:
            if self.can_allocate_resources(task):
                self.active_tasks[task.id] = task
                return True
            return False
    
    def deallocate_task(self, task_id: str):
        """Release resources from a completed task"""
        with self._lock:
            self.active_tasks.pop(task_id, None)

class ProgressMonitor:
    """Real-time progress monitoring and dashboard"""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.task_counts = defaultdict(int)
        self.completion_times = []
        self.errors = []
        self._lock = threading.Lock()
        self.dashboard_thread = None
        self.stop_dashboard = threading.Event()
    
    def update_task_status(self, task: Task):
        """Update task status tracking"""
        with self._lock:
            self.task_counts[task.status.value] += 1
            
            if task.status == TaskStatus.COMPLETED:
                if task.start_time and task.end_time:
                    duration = (task.end_time - task.start_time).total_seconds()
                    self.completion_times.append(duration)
            
            elif task.status == TaskStatus.FAILED:
                self.errors.append(f"{task.name}: {task.error}")
    
    def start_dashboard(self):
        """Start the real-time dashboard"""
        if not self.dashboard_thread or not self.dashboard_thread.is_alive():
            self.dashboard_thread = threading.Thread(target=self._dashboard_loop, daemon=True)
            self.dashboard_thread.start()
    
    def stop_dashboard_display(self):
        """Stop the dashboard display"""
        self.stop_dashboard.set()
        if self.dashboard_thread:
            self.dashboard_thread.join(timeout=2)
    
    def _dashboard_loop(self):
        """Dashboard display loop"""
        while not self.stop_dashboard.is_set():
            self._display_dashboard()
            time.sleep(5)  # Update every 5 seconds
    
    def _display_dashboard(self):
        """Display the current dashboard"""
        os.system('clear' if os.name == 'posix' else 'cls')
        
        elapsed = datetime.now() - self.start_time
        
        print("=" * 80)
        print("🎯 EMAIL DOMAIN EXTRACTION - ORCHESTRATOR DASHBOARD")
        print("=" * 80)
        print(f"⏱️  Runtime: {elapsed}")
        print(f"🕐 Started: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        with self._lock:
            total_tasks = sum(self.task_counts.values())
            completed = self.task_counts[TaskStatus.COMPLETED.value]
            failed = self.task_counts[TaskStatus.FAILED.value]
            running = self.task_counts[TaskStatus.RUNNING.value]
            pending = self.task_counts[TaskStatus.PENDING.value]
            
            if total_tasks > 0:
                progress = (completed / total_tasks) * 100
                print(f"📊 Progress: {progress:.1f}% ({completed}/{total_tasks} tasks)")
            else:
                print("📊 Progress: Initializing...")
            
            print(f"✅ Completed: {completed}")
            print(f"🔄 Running: {running}")
            print(f"⏳ Pending: {pending}")
            print(f"❌ Failed: {failed}")
            
            if self.completion_times:
                avg_time = sum(self.completion_times) / len(self.completion_times)
                print(f"⚡ Avg task time: {avg_time:.2f}s")
            
            if self.errors:
                print(f"\n🚨 Recent errors ({len(self.errors)} total):")
                for error in self.errors[-3:]:  # Show last 3 errors
                    print(f"   • {error}")
        
        # System metrics
        try:
            cpu = psutil.cpu_percent()
            memory = psutil.virtual_memory().percent
            print(f"\n💻 System: CPU {cpu:.1f}% | Memory {memory:.1f}%")
        except:
            pass
        
        print("=" * 80)

class RetryManager:
    """Manages task retry logic and strategies"""
    
    def __init__(self):
        self.retry_strategies = {
            'exponential_backoff': self._exponential_backoff,
            'linear_backoff': self._linear_backoff,
            'immediate': self._immediate_retry
        }
    
    def should_retry(self, task: Task) -> bool:
        """Determine if a task should be retried"""
        return task.retry_count < task.max_retries
    
    def calculate_retry_delay(self, task: Task, strategy: str = 'exponential_backoff') -> float:
        """Calculate retry delay based on strategy"""
        return self.retry_strategies.get(strategy, self._exponential_backoff)(task)
    
    def _exponential_backoff(self, task: Task) -> float:
        """Exponential backoff strategy"""
        return min(60, 2 ** task.retry_count)
    
    def _linear_backoff(self, task: Task) -> float:
        """Linear backoff strategy"""
        return task.retry_count * 10
    
    def _immediate_retry(self, task: Task) -> float:
        """Immediate retry strategy"""
        return 0

class Agent6Orchestrator:
    """Master orchestrator that coordinates all extraction agents"""
    
    def __init__(self, max_workers: int = 4, enable_dashboard: bool = True):
        self.max_workers = max_workers
        self.enable_dashboard = enable_dashboard
        
        # Core components
        self.task_queue = queue.PriorityQueue()
        self.completed_tasks = {}
        self.failed_tasks = {}
        self.active_tasks = {}
        
        # Managers
        self.resource_manager = ResourceManager()
        self.progress_monitor = ProgressMonitor()
        self.retry_manager = RetryManager()
        
        # Execution control
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.stop_event = threading.Event()
        self._lock = threading.Lock()
        
        # Results aggregation
        self.all_results = {
            'sent_domains': defaultdict(int),
            'received_domains': defaultdict(int),
            'extraction_stats': defaultdict(dict),
            'agent_performance': defaultdict(dict)
        }
        
        # Available extraction agents
        self.agents = self._initialize_agents()
        
        logger.info("Agent6 Orchestrator initialized")
    
    def _initialize_agents(self) -> Dict[str, Dict]:
        """Initialize available extraction agents"""
        agents = {
            'comprehensive_extractor': {
                'script': 'extract_comprehensive.py',
                'description': 'Comprehensive M365 folder-based extraction',
                'priority': Priority.HIGH,
                'timeout': 600,
                'resource_requirements': {'cpu_percent': 15.0, 'memory_percent': 10.0}
            },
            'best_extractor': {
                'script': 'best_extraction.py',
                'description': 'Optimized parallel user extraction',
                'priority': Priority.CRITICAL,
                'timeout': 300,
                'resource_requirements': {'cpu_percent': 25.0, 'memory_percent': 15.0}
            },
            'final_extractor': {
                'script': 'final_extraction.py',
                'description': 'Final comprehensive extraction',
                'priority': Priority.HIGH,
                'timeout': 450,
                'resource_requirements': {'cpu_percent': 20.0, 'memory_percent': 12.0}
            },
            'credential_extractor': {
                'script': 'extract_domains_with_credentials.py',
                'description': 'Direct credential-based extraction',
                'priority': Priority.NORMAL,
                'timeout': 300,
                'resource_requirements': {'cpu_percent': 10.0, 'memory_percent': 8.0}
            },
            'oauth_extractor': {
                'script': 'extract_with_oauth.py',
                'description': 'OAuth-based secure extraction',
                'priority': Priority.HIGH,
                'timeout': 360,
                'resource_requirements': {'cpu_percent': 12.0, 'memory_percent': 10.0}
            }
        }
        return agents
    
    def create_extraction_plan(self) -> List[Task]:
        """Create comprehensive extraction plan"""
        tasks = []
        task_id = 0
        
        # Primary extraction tasks
        primary_agents = ['best_extractor', 'comprehensive_extractor']
        for agent_name in primary_agents:
            if agent_name in self.agents:
                agent_info = self.agents[agent_name]
                task = Task(
                    id=f"primary_{task_id}",
                    name=f"Primary: {agent_info['description']}",
                    agent_script=agent_info['script'],
                    priority=agent_info['priority'],
                    timeout=agent_info['timeout'],
                    max_retries=2,
                    resource_requirements=agent_info['resource_requirements']
                )
                tasks.append(task)
                task_id += 1
        
        # Secondary/backup extraction tasks
        secondary_agents = ['final_extractor', 'oauth_extractor']
        for agent_name in secondary_agents:
            if agent_name in self.agents:
                agent_info = self.agents[agent_name]
                task = Task(
                    id=f"secondary_{task_id}",
                    name=f"Secondary: {agent_info['description']}",
                    agent_script=agent_info['script'],
                    priority=Priority.NORMAL,
                    timeout=agent_info['timeout'],
                    max_retries=1,
                    resource_requirements=agent_info['resource_requirements']
                )
                tasks.append(task)
                task_id += 1
        
        # Verification and merge task
        merge_task = Task(
            id="merge_results",
            name="Merge and deduplicate results",
            agent_script="merge_domain_results.py",
            priority=Priority.HIGH,
            timeout=120,
            dependencies=[t.id for t in tasks],
            resource_requirements={'cpu_percent': 5.0, 'memory_percent': 5.0}
        )
        tasks.append(merge_task)
        
        # Final report generation
        report_task = Task(
            id="generate_report",
            name="Generate comprehensive report",
            agent_script="internal_report_generator",  # Internal function
            priority=Priority.NORMAL,
            timeout=60,
            dependencies=["merge_results"],
            resource_requirements={'cpu_percent': 3.0, 'memory_percent': 3.0}
        )
        tasks.append(report_task)
        
        logger.info(f"Created extraction plan with {len(tasks)} tasks")
        return tasks
    
    def execute_task(self, task: Task) -> Task:
        """Execute a single task"""
        task.status = TaskStatus.RUNNING
        task.start_time = datetime.now()
        
        logger.info(f"Executing task: {task.name}")
        self.progress_monitor.update_task_status(task)
        
        try:
            # Allocate resources
            if not self.resource_manager.allocate_task(task):
                raise Exception("Insufficient resources available")
            
            # Execute the task based on its type
            if task.agent_script == "internal_report_generator":
                result = self._generate_comprehensive_report(task)
            else:
                result = self._execute_external_script(task)
            
            task.result = result
            task.status = TaskStatus.COMPLETED
            task.end_time = datetime.now()
            
            # Store results
            self._process_task_results(task, result)
            
            logger.info(f"Task completed: {task.name}")
            
        except Exception as e:
            task.error = str(e)
            task.status = TaskStatus.FAILED
            task.end_time = datetime.now()
            logger.error(f"Task failed: {task.name} - {e}")
        
        finally:
            # Release resources
            self.resource_manager.deallocate_task(task.id)
            self.progress_monitor.update_task_status(task)
        
        return task
    
    def _execute_external_script(self, task: Task) -> Dict:
        """Execute external Python script"""
        script_path = Path(__file__).parent / task.agent_script
        
        if not script_path.exists():
            raise FileNotFoundError(f"Script not found: {task.agent_script}")
        
        # Prepare command
        cmd = [sys.executable, str(script_path)] + task.args
        
        # Execute with timeout
        start_time = time.time()
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=script_path.parent
        )
        
        try:
            stdout, stderr = process.communicate(timeout=task.timeout)
            execution_time = time.time() - start_time
            
            if process.returncode != 0:
                raise Exception(f"Script failed with return code {process.returncode}: {stderr}")
            
            # Parse results from output files or stdout
            result = self._parse_execution_results(task, stdout, stderr)
            result['execution_time'] = execution_time
            result['return_code'] = process.returncode
            
            return result
            
        except subprocess.TimeoutExpired:
            process.kill()
            raise Exception(f"Task timed out after {task.timeout} seconds")
    
    def _parse_execution_results(self, task: Task, stdout: str, stderr: str) -> Dict:
        """Parse results from script execution"""
        result = {
            'stdout': stdout,
            'stderr': stderr,
            'sent_domains': {},
            'received_domains': {},
            'stats': {},
            'files_created': []
        }
        
        # Look for generated CSV files
        csv_patterns = [
            '*sent*.csv',
            '*received*.csv',
            '*domains*.csv',
            '*comprehensive*.csv',
            '*best*.csv'
        ]
        
        base_dir = Path(__file__).parent
        for pattern in csv_patterns:
            for csv_file in base_dir.glob(pattern):
                # Check if file was created recently (within last few minutes)
                if (datetime.now() - datetime.fromtimestamp(csv_file.stat().st_mtime)).seconds < 300:
                    result['files_created'].append(str(csv_file))
                    
                    # Parse CSV content
                    try:
                        domains_data = self._parse_csv_file(csv_file)
                        if 'sent' in csv_file.name.lower():
                            result['sent_domains'].update(domains_data)
                        elif 'received' in csv_file.name.lower():
                            result['received_domains'].update(domains_data)
                    except Exception as e:
                        logger.warning(f"Failed to parse CSV {csv_file}: {e}")
        
        # Extract stats from stdout
        result['stats'] = self._extract_stats_from_output(stdout)
        
        return result
    
    def _parse_csv_file(self, csv_file: Path) -> Dict[str, int]:
        """Parse domain data from CSV file"""
        domains = {}
        try:
            with open(csv_file, 'r', newline='', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Try common column names
                    domain = row.get('domain') or row.get('Domain')
                    count = row.get('count') or row.get('Count') or '1'
                    
                    if domain:
                        try:
                            domains[domain.lower()] = int(count)
                        except ValueError:
                            domains[domain.lower()] = 1
        except Exception as e:
            logger.error(f"Error parsing CSV {csv_file}: {e}")
        
        return domains
    
    def _extract_stats_from_output(self, output: str) -> Dict:
        """Extract statistics from script output"""
        stats = {}
        
        # Common patterns to extract
        patterns = {
            'total_users': r'(?:Total users|Users total|Found).{0,20}(\d+)',
            'messages_processed': r'(?:Messages|emails).{0,20}(\d+)',
            'domains_found': r'(?:domains|unique).{0,20}(\d+)',
            'execution_time': r'(?:time|took).{0,20}(\d+\.?\d*)'
        }
        
        import re
        for key, pattern in patterns.items():
            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                try:
                    stats[key] = float(match.group(1))
                except ValueError:
                    pass
        
        return stats
    
    def _process_task_results(self, task: Task, result: Dict):
        """Process and aggregate task results"""
        with self._lock:
            # Aggregate domain data
            if 'sent_domains' in result:
                for domain, count in result['sent_domains'].items():
                    self.all_results['sent_domains'][domain] += count
            
            if 'received_domains' in result:
                for domain, count in result['received_domains'].items():
                    self.all_results['received_domains'][domain] += count
            
            # Store task-specific stats
            self.all_results['extraction_stats'][task.id] = result.get('stats', {})
            
            # Store performance metrics
            if task.start_time and task.end_time:
                duration = (task.end_time - task.start_time).total_seconds()
                self.all_results['agent_performance'][task.id] = {
                    'duration': duration,
                    'agent': task.agent_script,
                    'status': task.status.value,
                    'domains_extracted': len(result.get('sent_domains', {})) + len(result.get('received_domains', {}))
                }
    
    def _generate_comprehensive_report(self, task: Task) -> Dict:
        """Generate comprehensive final report"""
        logger.info("Generating comprehensive report...")
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f'orchestrator_report_{timestamp}.txt'
        
        with open(report_file, 'w') as f:
            f.write("COMPREHENSIVE EMAIL DOMAIN EXTRACTION REPORT\n")
            f.write("=" * 70 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Orchestrator: Agent6 Master Orchestrator\n\n")
            
            # Execution summary
            f.write("EXECUTION SUMMARY\n")
            f.write("-" * 30 + "\n")
            total_tasks = len(self.completed_tasks) + len(self.failed_tasks)
            f.write(f"Total tasks: {total_tasks}\n")
            f.write(f"Completed: {len(self.completed_tasks)}\n")
            f.write(f"Failed: {len(self.failed_tasks)}\n")
            
            if self.progress_monitor.completion_times:
                avg_time = sum(self.progress_monitor.completion_times) / len(self.progress_monitor.completion_times)
                total_time = sum(self.progress_monitor.completion_times)
                f.write(f"Average task time: {avg_time:.2f}s\n")
                f.write(f"Total processing time: {total_time:.2f}s\n")
            
            # Domain results
            f.write(f"\nDOMAIN EXTRACTION RESULTS\n")
            f.write("-" * 30 + "\n")
            f.write(f"Unique sent domains: {len(self.all_results['sent_domains'])}\n")
            f.write(f"Unique received domains: {len(self.all_results['received_domains'])}\n")
            
            # Top domains
            if self.all_results['sent_domains']:
                f.write(f"\nTOP 20 DOMAINS SENT TO:\n")
                for i, (domain, count) in enumerate(
                    sorted(self.all_results['sent_domains'].items(), key=lambda x: x[1], reverse=True)[:20], 1
                ):
                    f.write(f"{i:2}. {domain:40} {count:6} emails\n")
            
            if self.all_results['received_domains']:
                f.write(f"\nTOP 20 DOMAINS RECEIVED FROM:\n")
                for i, (domain, count) in enumerate(
                    sorted(self.all_results['received_domains'].items(), key=lambda x: x[1], reverse=True)[:20], 1
                ):
                    f.write(f"{i:2}. {domain:40} {count:6} emails\n")
            
            # Agent performance
            f.write(f"\nAGENT PERFORMANCE ANALYSIS\n")
            f.write("-" * 30 + "\n")
            for task_id, perf in self.all_results['agent_performance'].items():
                f.write(f"Task: {task_id}\n")
                f.write(f"  Agent: {perf['agent']}\n")
                f.write(f"  Duration: {perf['duration']:.2f}s\n")
                f.write(f"  Status: {perf['status']}\n")
                f.write(f"  Domains: {perf['domains_extracted']}\n\n")
        
        # Save aggregated CSV files
        sent_file = f'orchestrator_sent_domains_{timestamp}.csv'
        received_file = f'orchestrator_received_domains_{timestamp}.csv'
        
        if self.all_results['sent_domains']:
            with open(sent_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['rank', 'domain', 'count'])
                for rank, (domain, count) in enumerate(
                    sorted(self.all_results['sent_domains'].items(), key=lambda x: x[1], reverse=True), 1
                ):
                    writer.writerow([rank, domain, count])
        
        if self.all_results['received_domains']:
            with open(received_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['rank', 'domain', 'count'])
                for rank, (domain, count) in enumerate(
                    sorted(self.all_results['received_domains'].items(), key=lambda x: x[1], reverse=True), 1
                ):
                    writer.writerow([rank, domain, count])
        
        return {
            'report_file': report_file,
            'sent_file': sent_file if self.all_results['sent_domains'] else None,
            'received_file': received_file if self.all_results['received_domains'] else None,
            'total_sent_domains': len(self.all_results['sent_domains']),
            'total_received_domains': len(self.all_results['received_domains']),
            'stats': {
                'total_tasks': len(self.completed_tasks) + len(self.failed_tasks),
                'completed_tasks': len(self.completed_tasks),
                'failed_tasks': len(self.failed_tasks)
            }
        }
    
    def run_orchestration(self):
        """Main orchestration execution"""
        logger.info("Starting orchestration process")
        
        if self.enable_dashboard:
            self.progress_monitor.start_dashboard()
        
        try:
            # Create extraction plan
            tasks = self.create_extraction_plan()
            
            # Add tasks to queue
            for task in tasks:
                priority_value = task.priority.value
                self.task_queue.put((priority_value, task.id, task))
            
            # Start task execution
            self._execute_all_tasks()
            
            # Generate final summary
            self._print_final_summary()
            
        except KeyboardInterrupt:
            logger.info("Orchestration interrupted by user")
            self.stop_event.set()
        except Exception as e:
            logger.error(f"Orchestration failed: {e}")
        finally:
            if self.enable_dashboard:
                self.progress_monitor.stop_dashboard_display()
            self.executor.shutdown(wait=True)
    
    def _execute_all_tasks(self):
        """Execute all tasks with dependency management"""
        pending_tasks = {}
        
        # Extract all tasks from queue
        while not self.task_queue.empty():
            try:
                priority, task_id, task = self.task_queue.get_nowait()
                pending_tasks[task_id] = task
            except queue.Empty:
                break
        
        while pending_tasks and not self.stop_event.is_set():
            # Find tasks ready for execution
            ready_tasks = []
            for task_id, task in pending_tasks.items():
                if self._dependencies_satisfied(task, self.completed_tasks):
                    ready_tasks.append(task)
            
            if not ready_tasks:
                # Check if we have failed dependencies
                if any(task.dependencies for task in pending_tasks.values()):
                    logger.warning("Waiting for dependencies to complete...")
                    time.sleep(5)
                    continue
                else:
                    # No ready tasks and no dependencies - something is wrong
                    logger.error("No tasks ready for execution")
                    break
            
            # Execute ready tasks in parallel
            futures = []
            for task in ready_tasks:
                if self.resource_manager.can_allocate_resources(task):
                    future = self.executor.submit(self._execute_with_retry, task)
                    futures.append(future)
                    self.active_tasks[task.id] = task
                    del pending_tasks[task.id]
                else:
                    logger.info(f"Waiting for resources for task: {task.name}")
            
            # Wait for completion
            if futures:
                for future in as_completed(futures):
                    completed_task = future.result()
                    self.active_tasks.pop(completed_task.id, None)
                    
                    if completed_task.status == TaskStatus.COMPLETED:
                        self.completed_tasks[completed_task.id] = completed_task
                    else:
                        self.failed_tasks[completed_task.id] = completed_task
            
            time.sleep(1)  # Brief pause between iterations
    
    def _dependencies_satisfied(self, task: Task, completed_tasks: Dict) -> bool:
        """Check if task dependencies are satisfied"""
        return all(dep_id in completed_tasks for dep_id in task.dependencies)
    
    def _execute_with_retry(self, task: Task) -> Task:
        """Execute task with retry logic"""
        max_attempts = task.max_retries + 1
        
        for attempt in range(max_attempts):
            if self.stop_event.is_set():
                task.status = TaskStatus.CANCELLED
                break
            
            if attempt > 0:
                task.status = TaskStatus.RETRYING
                delay = self.retry_manager.calculate_retry_delay(task)
                logger.info(f"Retrying task {task.name} in {delay}s (attempt {attempt + 1}/{max_attempts})")
                time.sleep(delay)
                task.retry_count += 1
            
            executed_task = self.execute_task(task)
            
            if executed_task.status == TaskStatus.COMPLETED:
                break
        
        return executed_task
    
    def _print_final_summary(self):
        """Print final execution summary"""
        print("\n" + "=" * 80)
        print("🎯 ORCHESTRATION COMPLETE - FINAL SUMMARY")
        print("=" * 80)
        
        total_tasks = len(self.completed_tasks) + len(self.failed_tasks)
        success_rate = (len(self.completed_tasks) / total_tasks * 100) if total_tasks > 0 else 0
        
        print(f"📊 Execution Statistics:")
        print(f"   • Total tasks: {total_tasks}")
        print(f"   • Completed: {len(self.completed_tasks)}")
        print(f"   • Failed: {len(self.failed_tasks)}")
        print(f"   • Success rate: {success_rate:.1f}%")
        
        print(f"\n📧 Domain Extraction Results:")
        print(f"   • Unique sent domains: {len(self.all_results['sent_domains']):,}")
        print(f"   • Unique received domains: {len(self.all_results['received_domains']):,}")
        
        total_interactions = (
            sum(self.all_results['sent_domains'].values()) +
            sum(self.all_results['received_domains'].values())
        )
        print(f"   • Total email interactions: {total_interactions:,}")
        
        # Show top domains
        if self.all_results['sent_domains']:
            top_sent = sorted(self.all_results['sent_domains'].items(), key=lambda x: x[1], reverse=True)[:5]
            print(f"\n📤 Top 5 domains sent to:")
            for i, (domain, count) in enumerate(top_sent, 1):
                print(f"   {i}. {domain}: {count:,} emails")
        
        if self.all_results['received_domains']:
            top_received = sorted(self.all_results['received_domains'].items(), key=lambda x: x[1], reverse=True)[:5]
            print(f"\n📥 Top 5 domains received from:")
            for i, (domain, count) in enumerate(top_received, 1):
                print(f"   {i}. {domain}: {count:,} emails")
        
        # Performance insights
        if self.all_results['agent_performance']:
            fastest_agent = min(
                self.all_results['agent_performance'].values(),
                key=lambda x: x['duration']
            )
            print(f"\n⚡ Performance Insights:")
            print(f"   • Fastest agent: {fastest_agent['agent']} ({fastest_agent['duration']:.2f}s)")
            
            total_processing_time = sum(
                perf['duration'] for perf in self.all_results['agent_performance'].values()
            )
            print(f"   • Total processing time: {total_processing_time:.2f}s")
        
        # Show created files
        report_files = [f for f in os.listdir('.') if f.startswith('orchestrator_') and f.endswith(('.txt', '.csv'))]
        if report_files:
            print(f"\n📁 Generated files:")
            for file in sorted(report_files):
                print(f"   • {file}")
        
        print("\n" + "=" * 80)
        print("✅ Orchestration completed successfully!")
        print("=" * 80)

def main():
    """Main entry point"""
    print("🚀 Agent 6 - Master Orchestrator Starting...")
    print("=" * 70)
    
    # Configuration
    max_workers = min(8, (os.cpu_count() or 1) + 4)  # Optimal worker count
    enable_dashboard = True
    
    print(f"Configuration:")
    print(f"  • Max workers: {max_workers}")
    print(f"  • Dashboard: {'Enabled' if enable_dashboard else 'Disabled'}")
    print(f"  • Working directory: {os.getcwd()}")
    
    # Check for required files
    required_files = [
        'azure_app_config.json',
        'extract_comprehensive.py',
        'best_extraction.py'
    ]
    
    missing_files = [f for f in required_files if not os.path.exists(f)]
    if missing_files:
        print(f"\n❌ Missing required files: {', '.join(missing_files)}")
        print("Please ensure all extraction scripts are available.")
        return 1
    
    print("✅ All required files found")
    
    # Initialize and run orchestrator
    try:
        orchestrator = Agent6Orchestrator(
            max_workers=max_workers,
            enable_dashboard=enable_dashboard
        )
        
        print("\n🎯 Starting comprehensive email domain extraction...")
        orchestrator.run_orchestration()
        
        return 0
        
    except Exception as e:
        logger.error(f"Orchestrator failed: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())