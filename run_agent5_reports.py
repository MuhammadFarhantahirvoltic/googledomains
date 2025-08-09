#!/usr/bin/env python3
"""
Agent5 Report Runner
Simple script to execute the comprehensive report generation
"""

import os
import sys
import argparse
from datetime import datetime

def main():
    parser = argparse.ArgumentParser(description='Agent5 Comprehensive Report Generator')
    parser.add_argument('--data-dir', '-d', 
                       help='Directory containing domain data files (default: current directory)')
    parser.add_argument('--test', '-t', action='store_true',
                       help='Run test suite instead of generating reports')
    parser.add_argument('--check-deps', '-c', action='store_true',
                       help='Check dependencies and exit')
    
    args = parser.parse_args()
    
    # Handle check dependencies
    if args.check_deps:
        try:
            from test_reports import check_dependencies
            success = check_dependencies()
            sys.exit(0 if success else 1)
        except ImportError:
            print("❌ Could not import test module")
            sys.exit(1)
    
    # Handle test mode
    if args.test:
        try:
            from test_reports import main as test_main
            success = test_main()
            sys.exit(0 if success else 1)
        except ImportError:
            print("❌ Could not import test module")
            sys.exit(1)
    
    # Normal report generation
    try:
        from agent5_reports import Agent5ReportGenerator
        
        print("🚀 Agent5 Comprehensive Report Generator")
        print("=" * 50)
        print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Initialize generator
        data_dir = args.data_dir or os.getcwd()
        print(f"📁 Data directory: {data_dir}")
        
        generator = Agent5ReportGenerator(data_dir)
        
        # Generate reports
        print("\n🔄 Generating comprehensive reports...")
        reports = generator.generate_all_reports()
        
        print("\n✅ Report generation completed successfully!")
        print(f"📂 Reports saved to: {generator.reports_dir}")
        
        # Display summary
        print("\n📋 Generated Reports:")
        for report_type, file_info in reports.items():
            if isinstance(file_info, (list, tuple)):
                for file_path in file_info:
                    print(f"   • {os.path.basename(file_path)}")
            else:
                print(f"   • {os.path.basename(file_info)}")
        
        print(f"\n⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("\n💡 Next steps:")
        print("   1. Review the executive summary HTML/PDF report")
        print("   2. Check security analysis for high-risk domains")
        print("   3. Review compliance recommendations")
        print("   4. Share relevant reports with stakeholders")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Try installing dependencies: pip install -r requirements_reports.txt")
        return False
        
    except Exception as e:
        print(f"❌ Error generating reports: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)