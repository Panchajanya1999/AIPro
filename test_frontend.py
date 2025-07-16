#!/usr/bin/env python3
"""
Simple test script to verify frontend API integration
"""

import subprocess
import time
import requests
import json
from pathlib import Path

def test_api_endpoints():
    """Test basic API endpoints to ensure they're working"""
    base_url = "http://127.0.0.1:8000"
    
    # Test endpoints
    endpoints = [
        ("GET", "/", "Root endpoint"),
        ("GET", "/health", "Health check"),
        ("GET", "/api/v1/system/health", "System health"),
        ("GET", "/api/v1/system/info", "System info"),
        ("GET", "/api/v1/database/stats", "Database stats"),
        ("GET", "/api/v1/database/sessions", "Sessions list"),
        ("GET", "/api/v1/questions/bank/stats", "Question bank stats"),
    ]
    
    print("Testing API endpoints...")
    print("-" * 50)
    
    for method, endpoint, description in endpoints:
        url = f"{base_url}{endpoint}"
        try:
            response = requests.get(url, timeout=10)
            status = "✅ PASS" if response.status_code == 200 else f"❌ FAIL ({response.status_code})"
            print(f"{status} - {description}: {endpoint}")
            
            if response.status_code != 200:
                print(f"    Error: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ FAIL - {description}: {endpoint}")
            print(f"    Error: {str(e)}")
    
    print("-" * 50)

def start_api_server():
    """Start the API server in background"""
    print("Starting API server...")
    try:
        # Kill any existing process on port 8000
        subprocess.run(["lsof", "-ti:8000"], capture_output=True, text=True, check=False)
        result = subprocess.run(["lsof", "-ti:8000"], capture_output=True, text=True, check=False)
        if result.stdout.strip():
            subprocess.run(["kill", "-9"] + result.stdout.strip().split(), check=False)
        
        # Start the server
        process = subprocess.Popen([
            "python", "-m", "uvicorn", "app.main:app", 
            "--host", "127.0.0.1", "--port", "8000"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait for server to start
        print("Waiting for server to start...")
        time.sleep(5)
        
        # Check if server is running
        try:
            response = requests.get("http://127.0.0.1:8000/health", timeout=5)
            if response.status_code == 200:
                print("✅ API server is running")
                return process
            else:
                print("❌ API server failed to start properly")
                return None
        except requests.exceptions.RequestException:
            print("❌ API server is not responding")
            return None
            
    except Exception as e:
        print(f"❌ Failed to start API server: {e}")
        return None

def create_test_data():
    """Create some test data for the frontend"""
    print("\nCreating test data...")
    
    # Test data
    test_job_description = """
    Software Engineer Position
    
    We are looking for a skilled Software Engineer to join our team. 
    Requirements:
    - 3+ years of Python experience
    - Experience with web frameworks
    - Knowledge of databases
    - Problem-solving skills
    """
    
    test_resume = """
    John Doe
    Software Engineer
    
    Experience:
    - 5 years Python development
    - Django and Flask frameworks
    - PostgreSQL and MongoDB
    - Strong problem-solving abilities
    """
    
    try:
        # Test interview preparation
        response = requests.post("http://127.0.0.1:8000/api/v1/interview/prepare", 
                               json={
                                   "job_description": test_job_description,
                                   "resume": test_resume
                               }, timeout=30)
        
        if response.status_code == 200:
            session_data = response.json()
            print(f"✅ Created test interview session: {session_data['session_id']}")
            return session_data
        else:
            print(f"❌ Failed to create test session: {response.status_code}")
            print(f"    Error: {response.text}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Failed to create test data: {e}")
        return None

def check_frontend_files():
    """Check if all frontend files exist"""
    print("\nChecking frontend files...")
    
    required_files = [
        "frontend/index.html",
        "frontend/assets/css/style.css",
        "frontend/assets/css/components.css",
        "frontend/assets/js/api.js",
        "frontend/assets/js/components.js",
        "frontend/assets/js/app.js",
        "frontend/README.md"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
        else:
            print(f"✅ {file_path}")
    
    if missing_files:
        print(f"\n❌ Missing files: {missing_files}")
        return False
    else:
        print("\n✅ All frontend files are present")
        return True

def main():
    """Main test function"""
    print("AIPPro Frontend Integration Test")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not Path("app/main.py").exists():
        print("❌ Please run this script from the backend directory")
        return
    
    # Check frontend files
    if not check_frontend_files():
        return
    
    # Start API server
    server_process = start_api_server()
    if not server_process:
        return
    
    try:
        # Test API endpoints
        test_api_endpoints()
        
        # Create test data
        test_session = create_test_data()
        
        print("\n" + "=" * 50)
        print("Frontend Test Results:")
        print("=" * 50)
        
        if test_session:
            print("✅ API integration working")
            print("✅ Test data created successfully")
            print(f"✅ Test session ID: {test_session['session_id']}")
            print(f"✅ Generated {len(test_session['questions'])} questions")
            
            print("\n📋 Frontend Usage Instructions:")
            print("1. Open frontend/index.html in your browser")
            print("2. The API server is running on http://127.0.0.1:8000")
            print("3. Test the interview flow with the prepared session")
            print("4. Check the Sessions page to see the test session")
            print("5. Use the Database page to view analytics")
            print("6. Monitor system health in the System page")
            
        else:
            print("❌ API integration has issues")
            print("❌ Frontend may not work properly")
        
        print("\n💡 Frontend Features:")
        print("- Complete interview workflow")
        print("- File upload support")
        print("- Audio recording")
        print("- Real-time transcription")
        print("- Session management")
        print("- Database analytics")
        print("- System monitoring")
        print("- Responsive design")
        
        print(f"\n🚀 Frontend URL: file://{Path.cwd()}/frontend/index.html")
        print(f"🔧 API Base URL: http://127.0.0.1:8000")
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Test interrupted by user")
    
    finally:
        # Clean up
        if server_process:
            print("\n🧹 Cleaning up...")
            server_process.terminate()
            server_process.wait()

if __name__ == "__main__":
    main()