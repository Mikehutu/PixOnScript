#!/usr/bin/env python3
"""
PixONscript Enhanced UI Launcher

This script starts the PixONscript Creative AI Platform with automatic content management.
It ensures all completed videos are downloaded before starting the interface.
"""

import os
import sys
import time
import subprocess
from pathlib import Path

def ensure_video_downloads():
    """Ensure all completed videos are downloaded before starting UI."""
    print("🔍 Checking for videos to download...")
    
    try:
        # Add src to path
        sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
        
        from utils.video_manager import EnhancedVideoManager
        
        # Initialize manager
        manager = EnhancedVideoManager()
        
        # Run auto-download
        results = manager.auto_download_completed_videos()
        
        downloaded = results.get('downloaded', 0)
        total_found = results.get('total_found', 0)
        
        if downloaded > 0:
            print(f"✅ Downloaded {downloaded} videos")
        elif total_found > 0:
            print(f"📄 All {total_found} videos already downloaded")
        else:
            print("📂 No videos found to download")
        
        return True
        
    except Exception as e:
        print(f"⚠️  Warning: Could not auto-download videos: {e}")
        return False

def start_streamlit():
    """Start the Streamlit application."""
    print("🚀 Starting Streamlit UI...")
    
    # Ensure we're in the right directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Run streamlit
    cmd = ["streamlit", "run", "src/ui.py", "--server.port", "8501"]
    subprocess.run(cmd)

if __name__ == "__main__":
    print("� PixONscript - Creative AI Platform")
    print("=" * 40)
    
    # Check for video downloads
    ensure_video_downloads()
    
    # Start UI
    start_streamlit()
