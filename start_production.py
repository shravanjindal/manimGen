#!/usr/bin/env python3
"""
Quick Production Mode Starter for Manim Animation Generator

This script automatically:
1. Builds the frontend (if needed)
2. Starts the backend in production mode
3. Opens the browser

Perfect for avoiding ad blocker issues!
"""

import os
import subprocess
import sys
import webbrowser
from pathlib import Path

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Fallback: manual .env loading if python-dotenv not available
    env_file = Path(".env")
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value


def build_frontend_if_needed():
    """Build the frontend if dist folder doesn't exist or is outdated."""
    frontend_path = Path("frontend")
    dist_path = frontend_path / "dist"
    package_json = frontend_path / "package.json"
    
    if not frontend_path.exists():
        print("❌ Frontend directory not found!")
        return False
    
    # Check if build is needed
    build_needed = False
    
    if not dist_path.exists():
        print("📦 No build found, building frontend...")
        build_needed = True
    elif package_json.exists():
        # Check if package.json is newer than dist
        package_time = package_json.stat().st_mtime
        dist_time = dist_path.stat().st_mtime
        if package_time > dist_time:
            print("📦 Dependencies updated, rebuilding frontend...")
            build_needed = True
    
    if build_needed:
        print("🔨 Building frontend (this may take a moment)...")
        
        # Try different npm commands
        npm_commands = ["npm", "npm.cmd", "npm.exe"]
        
        for npm_cmd in npm_commands:
            try:
                subprocess.check_call([npm_cmd, "run", "build"], cwd=frontend_path)
                print("✅ Frontend built successfully!")
                return True
            except FileNotFoundError:
                continue
            except subprocess.CalledProcessError as e:
                print(f"❌ Build failed with {npm_cmd}: {e}")
                continue
        
        print("❌ Could not build frontend - no npm command found")
        print("💡 Please install Node.js or fix your PATH")
        return False
    else:
        print("✅ Frontend build is up to date")
        return True


def check_environment():
    """Check if environment variables are set."""
    openai_key = os.getenv("OPENAI_API_KEY")
    tavily_key = os.getenv("TAVILY_API_KEY")
    
    if not openai_key:
        print("❌ OPENAI_API_KEY not set!")
        print("💡 Run: python setup_env.py")
        return False
    
    if not tavily_key:
        print("❌ TAVILY_API_KEY not set!")
        print("💡 Run: python setup_env.py")
        return False
    
    print("✅ Environment variables loaded successfully")
    return True


def start_production_server():
    """Start the backend server in production mode."""
    print("\n🚀 Starting production server...")
    print("🌐 Application will be available at: http://localhost:8000")
    print("📊 API docs at: http://localhost:8000/docs")
    print("\n💡 This production mode avoids ad blocker issues!")
    print("   Press Ctrl+C to stop the server")
    print("")
    
    # Open browser
    try:
        webbrowser.open("http://localhost:8000")
        print("🌐 Opening browser...")
    except Exception:
        print("💡 Manually open: http://localhost:8000")
    
    try:
        # Import and run the server
        from pipeline.web_server import run_server
        run_server(host="0.0.0.0", port=8000, reload=False)
    except ImportError:
        print("❌ Could not import web server module")
        print("   Make sure you're running from the project root directory")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        sys.exit(1)


def main():
    """Main function."""
    print("🎬 MANIM ANIMATION GENERATOR - PRODUCTION MODE")
    print("=" * 60)
    print("🛡️ Ad Blocker Safe • 🚀 Fast Loading • 🎯 Production Ready")
    print("")
    
    # Check environment
    if not check_environment():
        sys.exit(1)
    
    # Build frontend if needed
    if not build_frontend_if_needed():
        sys.exit(1)
    
    # Start production server
    start_production_server()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Server stopped. Goodbye!")
        sys.exit(0) 