#!/usr/bin/env python3
"""
Launch script for Agent6 Orchestrator
Provides easy startup with configuration options
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

def check_requirements():
    """Check if all required dependencies are available."""
    required_modules = [
        'requests', 'psutil', 'csv', 'json', 'threading', 'queue',
        'concurrent.futures', 'dataclasses', 'collections', 'datetime'
    ]
    
    missing_modules = []
    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing_modules.append(module)
    
    if missing_modules:
        print(f"❌ Missing required modules: {', '.join(missing_modules)}")
        print("\nInstall missing modules with:")
        print(f"pip install {' '.join(missing_modules)}")
        return False
    
    return True

def check_files():
    """Check if required files exist."""
    required_files = [
        'agent6_orchestrator.py',
        'azure_app_config.json'
    ]
    
    recommended_files = [
        'extract_comprehensive.py',
        'best_extraction.py',
        'merge_domain_results.py'
    ]
    
    missing_required = []
    missing_recommended = []
    
    for file in required_files:
        if not os.path.exists(file):
            missing_required.append(file)
    
    for file in recommended_files:
        if not os.path.exists(file):
            missing_recommended.append(file)
    
    if missing_required:
        print(f"❌ Missing required files: {', '.join(missing_required)}")
        return False
    
    if missing_recommended:
        print(f"⚠️  Missing recommended files: {', '.join(missing_recommended)}")
        print("   Some extraction agents may not be available")
    
    return True

def main():
    parser = argparse.ArgumentParser(
        description='Launch Agent6 Email Domain Extraction Orchestrator',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python launch_orchestrator.py                    # Standard launch
  python launch_orchestrator.py --no-dashboard    # Run without dashboard
  python launch_orchestrator.py --workers 8       # Use 8 worker threads
  python launch_orchestrator.py --dry-run         # Check setup only
        """
    )
    
    parser.add_argument('--workers', type=int, default=4,
                       help='Number of worker threads (default: 4)')
    parser.add_argument('--no-dashboard', action='store_true',
                       help='Disable real-time dashboard')
    parser.add_argument('--dry-run', action='store_true',
                       help='Check setup and configuration only')
    parser.add_argument('--verbose', action='store_true',
                       help='Enable verbose logging')
    parser.add_argument('--config', type=str, default='azure_app_config.json',
                       help='Path to Azure app configuration file')
    
    args = parser.parse_args()
    
    print("🚀 Agent6 Orchestrator Launcher")
    print("=" * 50)
    
    # Check Python version
    if sys.version_info < (3, 7):
        print("❌ Python 3.7 or higher is required")
        sys.exit(1)
    
    print(f"✅ Python {sys.version.split()[0]}")
    
    # Check requirements
    print("\n🔍 Checking requirements...")
    if not check_requirements():
        sys.exit(1)
    
    print("✅ All required modules available")
    
    # Check files
    print("\n📁 Checking files...")
    if not check_files():
        sys.exit(1)
    
    print("✅ Required files found")
    
    # Check configuration
    print(f"\n⚙️  Checking configuration ({args.config})...")
    if not os.path.exists(args.config):
        print(f"❌ Configuration file not found: {args.config}")
        print("\nCreate the configuration file with your Azure app credentials:")
        print("""{
  "tenant_id": "your-tenant-id-or-domain",
  "client_id": "your-client-id", 
  "client_secret": "your-client-secret"
}""")
        sys.exit(1)
    
    try:
        import json
        with open(args.config, 'r') as f:
            config = json.load(f)
        
        required_keys = ['tenant_id', 'client_id', 'client_secret']
        missing_keys = [key for key in required_keys if key not in config]
        
        if missing_keys:
            print(f"❌ Missing configuration keys: {', '.join(missing_keys)}")
            sys.exit(1)
        
        print("✅ Configuration valid")
        
    except json.JSONDecodeError:
        print("❌ Invalid JSON in configuration file")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error reading configuration: {e}")
        sys.exit(1)
    
    # Show current directory and found extraction scripts
    print(f"\n📂 Working directory: {os.getcwd()}")
    
    extraction_scripts = [
        f for f in os.listdir('.')
        if f.endswith('.py') and ('extract' in f.lower() or f.startswith('best_'))
    ]
    
    if extraction_scripts:
        print(f"🔧 Found extraction scripts: {', '.join(extraction_scripts)}")
    else:
        print("⚠️  No extraction scripts found")
    
    if args.dry_run:
        print("\n✅ Dry run complete - setup looks good!")
        print("\nRun without --dry-run to start the orchestrator")
        sys.exit(0)
    
    # Launch orchestrator
    print(f"\n🎯 Launching orchestrator...")
    print(f"   Workers: {args.workers}")
    print(f"   Dashboard: {'Disabled' if args.no_dashboard else 'Enabled'}")
    print(f"   Config: {args.config}")
    print(f"   Verbose: {'Yes' if args.verbose else 'No'}")
    
    # Prepare environment
    env = os.environ.copy()
    if args.verbose:
        env['ORCHESTRATOR_VERBOSE'] = '1'
    if args.no_dashboard:
        env['ORCHESTRATOR_NO_DASHBOARD'] = '1'
    env['ORCHESTRATOR_WORKERS'] = str(args.workers)
    env['ORCHESTRATOR_CONFIG'] = args.config
    
    try:
        # Launch the orchestrator
        result = subprocess.run([
            sys.executable,
            'agent6_orchestrator.py'
        ], env=env, cwd=os.getcwd())
        
        print(f"\n🎯 Orchestrator finished with exit code: {result.returncode}")
        
        if result.returncode == 0:
            print("✅ Extraction completed successfully!")
            
            # Show generated files
            report_files = [
                f for f in os.listdir('.')
                if f.startswith('orchestrator_') and f.endswith(('.txt', '.csv'))
            ]
            
            if report_files:
                print(f"\n📄 Generated files:")
                for file in sorted(report_files):
                    size = os.path.getsize(file)
                    print(f"   • {file} ({size:,} bytes)")
        else:
            print("❌ Orchestrator encountered errors - check the logs")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n❌ Failed to launch orchestrator: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()