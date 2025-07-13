# run_api.py

"""
Run the AIPPro Interview API server.

Usage:
    python run_api.py
    
Or with custom host/port:
    python run_api.py --host 0.0.0.0 --port 8080
"""

import os
import sys
import argparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def main():
    parser = argparse.ArgumentParser(description="Run AIPPro Interview API")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    parser.add_argument("--workers", type=int, default=1, help="Number of worker processes")
    
    args = parser.parse_args()
    
    # Check if required directories exist
    if not os.path.exists("resources"):
        print("Warning: 'resources' directory not found. Some features may not work.")
    
    if not os.path.exists("app"):
        print("Error: 'app' directory not found. Did you create the API structure?")
        sys.exit(1)
    
    print(f"""
    ╔═══════════════════════════════════════════╗
    ║         AIPPro Interview API              ║
    ╚═══════════════════════════════════════════╝
    
    Starting server...
    - Host: {args.host}
    - Port: {args.port}
    - Reload: {args.reload}
    - API Docs: http://{args.host}:{args.port}/docs
    - Health Check: http://{args.host}:{args.port}/health
    
    Press CTRL+C to stop
    """)
    
    # Import and run uvicorn
    try:
        import uvicorn
    except ImportError:
        print("Error: uvicorn not installed. Run: pip install uvicorn")
        sys.exit(1)
    
    # Run the server
    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        workers=args.workers if not args.reload else 1,
        log_level="info"
    )

if __name__ == "__main__":
    main()
