#!/usr/bin/env python3
"""
SentryVision Quick Start Script
Quick setup and testing for development environment
"""

import os
import sys
import subprocess
import time
import webbrowser
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ required. Current version:", sys.version)
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True

def check_dependencies():
    """Check if required packages are installed"""
    required_packages = [
        'opencv-python-headless',
        'numpy',
        'Flask',
        'Flask-SocketIO',
        'eventlet'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing packages: {', '.join(missing_packages)}")
        print("Installing missing packages...")
        try:
            subprocess.run([
                sys.executable, '-m', 'pip', 'install', *missing_packages
            ], check=True)
            print("✅ Dependencies installed")
        except subprocess.CalledProcessError:
            print("❌ Failed to install dependencies")
            return False
    else:
        print("✅ All dependencies are installed")
    
    return True

def create_directories():
    """Create necessary directories"""
    directories = [
        'snapshots',
        'uploaded_videos',
        'recorded_streams',
        'logs'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Created directory: {directory}")

def check_camera():
    """Check if camera is available"""
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret:
                print("✅ Camera is working")
                return True
            else:
                print("⚠️ Camera detected but can't read frames")
                return False
        else:
            print("⚠️ No camera detected")
            return False
    except Exception as e:
        print(f"⚠️ Camera check failed: {e}")
        return False

def start_development_server():
    """Start the development server"""
    print("\n🚀 Starting SentryVision development server...")
    print("=" * 50)
    
    # Set development environment
    os.environ['FLASK_ENV'] = 'development'
    os.environ['FLASK_DEBUG'] = '1'
    
    try:
        # Start the Flask app
        from app import app
        print("✅ Flask app loaded successfully")
        print("🌐 Starting server on http://localhost:5000")
        print("📱 Open your browser to access the dashboard")
        print("⏹️ Press Ctrl+C to stop the server")
        print("=" * 50)
        
        # Open browser after a short delay
        def open_browser():
            time.sleep(2)
            try:
                webbrowser.open('http://localhost:5000')
            except:
                pass
        
        import threading
        browser_thread = threading.Thread(target=open_browser)
        browser_thread.daemon = True
        browser_thread.start()
        
        # Run the app
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=True,
            use_reloader=False
        )
        
    except ImportError as e:
        print(f"❌ Failed to import app: {e}")
        print("Make sure you're in the correct directory and all files exist")
        return False
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return False

def run_tests():
    """Run basic tests"""
    print("\n🧪 Running basic tests...")
    
    tests = [
        ("Import motion detector", lambda: __import__('motion_detector')),
        ("Import ROI manager", lambda: __import__('roi_manager')),
        ("Import alert system", lambda: __import__('alert_system')),
        ("Import event database", lambda: __import__('event_db')),
        ("Import configuration", lambda: __import__('config')),
    ]
    
    passed = 0
    for test_name, test_func in tests:
        try:
            test_func()
            print(f"✅ {test_name}")
            passed += 1
        except Exception as e:
            print(f"❌ {test_name}: {e}")
    
    print(f"\n📊 Tests: {passed}/{len(tests)} passed")
    return passed == len(tests)

def show_help():
    """Show help information"""
    print("""
🔍 SentryVision Quick Start Help
================================

Available commands:
  start     - Start development server
  test      - Run basic tests
  check     - Check system requirements
  help      - Show this help message

Examples:
  python quickstart.py start    # Start the server
  python quickstart.py test     # Run tests
  python quickstart.py check    # Check requirements

For production deployment, use:
  python deploy.py

For more information, see README.md
""")

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("🔍 SentryVision Quick Start")
        print("=" * 30)
        print("Usage: python quickstart.py <command>")
        print("Commands: start, test, check, help")
        print("Use 'python quickstart.py help' for more information")
        return
    
    command = sys.argv[1].lower()
    
    if command == 'help':
        show_help()
    elif command == 'check':
        print("🔍 Checking system requirements...")
        check_python_version()
        check_dependencies()
        create_directories()
        check_camera()
    elif command == 'test':
        run_tests()
    elif command == 'start':
        if not check_python_version():
            return
        if not check_dependencies():
            return
        create_directories()
        check_camera()
        if not run_tests():
            print("⚠️ Some tests failed, but continuing...")
        start_development_server()
    else:
        print(f"❌ Unknown command: {command}")
        print("Use 'python quickstart.py help' for available commands")

if __name__ == "__main__":
    main()
