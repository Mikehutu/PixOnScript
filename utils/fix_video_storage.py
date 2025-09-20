#!/usr/bin/env python3
"""
Enhanced Video Library Manager

This script runs auto-download and video management functions to ensure
all completed videos are downloaded and available in the UI.
"""

import os
import sys
import time
import json
from pathlib import Path

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def fix_video_storage():
    """Fix video storage issues by ensuring all completed videos are downloaded."""
    print("🔧 Fixing video storage issues...")
    
    try:
        # Import after path setup
        from video_manager import EnhancedVideoManager
        
        # Initialize manager
        manager = EnhancedVideoManager()
        
        # Run auto-download
        print("📥 Running auto-download...")
        results = manager.auto_download_completed_videos()
        
        print(f"✅ Download results:")
        print(f"  - Found: {results.get('total_found', 0)}")
        print(f"  - Downloaded: {results.get('downloaded', 0)}")
        print(f"  - Already had: {results.get('already_downloaded', 0)}")
        print(f"  - Failed: {results.get('failed', 0)}")
        
        # Get library summary
        summary = manager.get_video_library_summary()
        print(f"\n📊 Library summary:")
        print(f"  - Total videos: {summary.get('total_videos', 0)}")
        print(f"  - Total size: {summary.get('total_size_mb', 0):.1f} MB")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    fix_video_storage()
