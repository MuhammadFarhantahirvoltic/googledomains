#!/usr/bin/env python3
"""
Test script for Agent6 Orchestrator
Validates setup and runs basic functionality tests
"""

import os
import sys
import json
import importlib
import subprocess
from pathlib import Path

def test_imports():
    """Test that all required modules can be imported."""
    print("Testing imports...")
    
    required_modules = [
        'requests', 'json', 'threading', 'queue', 'concurrent.futures',
        'datetime', 'collections', 'dataclasses', 'enum', 'csv', 'psutil'
    ]
    
    failed_imports = []
    
    for module in required_modules:
        try:
            importlib.import_module(module)
            print(f"  ✅ {module}")
        except ImportError as e:
            print(f"  ❌ {module}: {e}")
            failed_imports.append(module)
    
    if failed_imports:
        print(f"\n❌ Failed to import: {', '.join(failed_imports)}")
        print("Install missing modules with: pip install " + ' '.join(failed_imports))
        return False
    
    return True

def test_configuration():
    """Test Azure configuration file."""
    print("\nTesting configuration...")
    
    config_file = 'azure_app_config.json'
    if not os.path.exists(config_file):
        print(f"  ❌ Configuration file not found: {config_file}")
        return False
    
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        required_keys = ['tenant_id', 'client_id', 'client_secret']
        missing_keys = [key for key in required_keys if key not in config or not config[key]]
        
        if missing_keys:
            print(f"  ❌ Missing configuration keys: {', '.join(missing_keys)}")
            return False
        
        print("  ✅ Configuration file valid")
        print(f"    Tenant: {config['tenant_id']}")
        print(f"    Client ID: {config['client_id'][:8]}...")
        
        return True
        
    except json.JSONDecodeError:
        print("  ❌ Invalid JSON in configuration file")
        return False
    except Exception as e:
        print(f"  ❌ Error reading configuration: {e}")
        return False

def test_files():
    """Test that required files exist."""
    print("\nTesting files...")
    
    required_files = [
        'agent6_orchestrator.py',
        'azure_app_config.json',
        'launch_orchestrator.py'
    ]
    
    optional_files = [
        'extract_comprehensive.py',
        'best_extraction.py',
        'merge_domain_results.py',
        'final_extraction.py'
    ]
    
    missing_required = []
    missing_optional = []
    
    for file in required_files:
        if os.path.exists(file):
            print(f"  ✅ {file}")
        else:
            print(f"  ❌ {file}")
            missing_required.append(file)
    
    for file in optional_files:
        if os.path.exists(file):
            print(f"  ✅ {file} (optional)")
        else:
            print(f"  ⚠️  {file} (optional)")
            missing_optional.append(file)
    
    if missing_required:
        print(f"\n❌ Missing required files: {', '.join(missing_required)}")
        return False
    
    if missing_optional:
        print(f"\n⚠️  Missing optional files: {', '.join(missing_optional)}")
        print("   Some extraction agents may not be available")
    
    return True

def test_orchestrator_import():
    """Test importing the orchestrator module."""
    print("\nTesting orchestrator import...")
    
    try:
        # Add current directory to path
        sys.path.insert(0, os.getcwd())
        
        # Try to import the orchestrator
        import agent6_orchestrator
        print("  ✅ agent6_orchestrator.py imports successfully")
        
        # Test basic class instantiation
        orchestrator = agent6_orchestrator.Agent6Orchestrator(max_workers=2, enable_dashboard=False)
        print("  ✅ Agent6Orchestrator class instantiation works")
        
        # Test agent initialization
        agents = orchestrator._initialize_agents()
        print(f"  ✅ Found {len(agents)} configured agents")
        
        # Test task creation
        tasks = orchestrator.create_extraction_plan()
        print(f"  ✅ Created extraction plan with {len(tasks)} tasks")
        
        return True
        
    except ImportError as e:
        print(f"  ❌ Failed to import orchestrator: {e}")
        return False
    except Exception as e:
        print(f"  ❌ Error testing orchestrator: {e}")
        return False

def test_system_resources():
    """Test system resource monitoring."""
    print("\nTesting system resources...")
    
    try:
        import psutil
        
        # Test CPU
        cpu = psutil.cpu_percent(interval=1)
        print(f"  ✅ CPU usage: {cpu:.1f}%")
        
        # Test memory
        memory = psutil.virtual_memory()
        print(f"  ✅ Memory usage: {memory.percent:.1f}% ({memory.used // 1024**3}GB used)")
        
        # Test disk
        disk = psutil.disk_usage('/')
        print(f"  ✅ Disk usage: {disk.percent:.1f}% ({disk.free // 1024**3}GB free)")
        
        # Resource warnings
        if cpu > 80:
            print("  ⚠️  High CPU usage detected")
        if memory.percent > 85:
            print("  ⚠️  High memory usage detected")
        if disk.percent > 90:
            print("  ⚠️  Low disk space detected")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error checking system resources: {e}")
        return False

def test_launcher():
    """Test the launcher script."""
    print("\nTesting launcher...")
    
    try:
        # Test dry run
        result = subprocess.run([
            sys.executable, 'launch_orchestrator.py', '--dry-run'
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("  ✅ Launcher dry run successful")
            return True
        else:
            print(f"  ❌ Launcher dry run failed: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("  ❌ Launcher dry run timed out")
        return False
    except Exception as e:
        print(f"  ❌ Error testing launcher: {e}")
        return False

def run_all_tests():
    """Run all tests and return overall result."""
    print("🧪 Agent6 Orchestrator Test Suite")
    print("=" * 50)
    
    tests = [
        ("Imports", test_imports),
        ("Configuration", test_configuration),
        ("Files", test_files),
        ("Orchestrator", test_orchestrator_import),
        ("System Resources", test_system_resources),
        ("Launcher", test_launcher)
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ❌ {test_name} test crashed: {e}")
            failed += 1
    
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print(f"🎯 Success Rate: {passed/(passed+failed)*100:.1f}%")
    
    if failed == 0:
        print("\n🎉 All tests passed! Orchestrator is ready to run.")
        print("\nNext steps:")
        print("1. Run: python launch_orchestrator.py --dry-run")
        print("2. Run: python launch_orchestrator.py")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Fix issues before running orchestrator.")
    
    return failed == 0

def main():
    """Main test runner."""
    if len(sys.argv) > 1 and sys.argv[1] == '--help':
        print("Agent6 Orchestrator Test Suite")
        print("\nUsage: python test_orchestrator.py")
        print("\nThis script validates the orchestrator setup and configuration.")
        sys.exit(0)
    
    success = run_all_tests()
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()