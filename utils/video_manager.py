#!/usr/bin/env python3
"""
Enhanced Video Management System for Veo3 Automation

This script provides enhanced video management capabilities including:
- Auto-downloading completed videos
- Local video library management
- Session data recovery
- Video file organization
- Enhanced UI integration

Usage:
    python video_manager.py [--auto-download] [--organize] [--cleanup]
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from session_manager import SessionManager
from agent import PromptAgent
from models import AppConfig


class EnhancedVideoManager:
    """Enhanced video management with better local storage and organization."""
    
    def __init__(self, config: Optional[AppConfig] = None):
        """Initialize the enhanced video manager."""
        self.config = config or self._load_config()
        self.session_manager = SessionManager()
        
        # Enhanced video storage directories
        self.base_video_dir = Path("data/videos")
        self.completed_dir = self.base_video_dir / "completed"
        self.temp_dir = self.base_video_dir / "temp"
        self.thumbnails_dir = self.base_video_dir / "thumbnails"
        
        # Create directories
        for directory in [self.completed_dir, self.temp_dir, self.thumbnails_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        print(f"📁 Video directories initialized:")
        print(f"  - Completed: {self.completed_dir}")
        print(f"  - Temp: {self.temp_dir}")
        print(f"  - Thumbnails: {self.thumbnails_dir}")
    
    def _load_config(self) -> AppConfig:
        """Load configuration from environment."""
        from dotenv import load_dotenv
        load_dotenv()
        
        return AppConfig(
            brave_api_key=os.getenv("BRAVE_API_KEY", "demo_key"),
            fal_api_key=os.getenv("FAL_KEY", "demo_key"),
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY", "demo_key")
        )
    
    def auto_download_completed_videos(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Automatically download all completed videos that haven't been downloaded yet.
        
        Args:
            user_id: Optional user ID to filter downloads
            
        Returns:
            Dictionary with download results
        """
        print("🔍 Checking for completed videos to download...")
        
        try:
            # Get all sessions
            all_sessions = []
            sessions_dir = Path("data/sessions")
            
            if sessions_dir.exists():
                for session_file in sessions_dir.glob("*.json"):
                    try:
                        with open(session_file, 'r') as f:
                            session_data = json.load(f)
                            if user_id is None or session_data.get('user_id') == user_id:
                                all_sessions.append(session_data)
                    except Exception as e:
                        print(f"⚠️  Error reading session {session_file}: {e}")
            
            download_results = {
                "total_found": 0,
                "downloaded": 0,
                "already_downloaded": 0,
                "failed": 0,
                "details": []
            }
            
            # Process all video requests
            for session in all_sessions:
                video_requests = session.get('video_requests', [])
                
                for video_data in video_requests:
                    if video_data.get('status') == 'completed' and video_data.get('video_url'):
                        download_results["total_found"] += 1
                        request_id = video_data.get('request_id')
                        
                        # Check if already downloaded
                        local_path = video_data.get('local_video_path')
                        if local_path and os.path.exists(local_path):
                            download_results["already_downloaded"] += 1
                            print(f"✅ Already downloaded: {request_id[:12]}...")
                            continue
                        
                        # Download the video
                        print(f"📥 Downloading: {request_id[:12]}...")
                        result = self._download_video_enhanced(
                            request_id=request_id,
                            video_url=video_data['video_url'],
                            metadata=video_data
                        )
                        
                        if result["success"]:
                            download_results["downloaded"] += 1
                            print(f"✅ Downloaded: {result['local_path']}")
                            
                            # Update session data
                            video_data['local_video_path'] = result['local_path']
                            self._save_session_data(session)
                            
                        else:
                            download_results["failed"] += 1
                            print(f"❌ Failed: {result['error']}")
                        
                        download_results["details"].append({
                            "request_id": request_id,
                            "success": result["success"],
                            "local_path": result.get("local_path"),
                            "error": result.get("error")
                        })
            
            print(f"\n📊 Download Summary:")
            print(f"  - Total found: {download_results['total_found']}")
            print(f"  - Downloaded: {download_results['downloaded']}")
            print(f"  - Already downloaded: {download_results['already_downloaded']}")
            print(f"  - Failed: {download_results['failed']}")
            
            return download_results
        
        except Exception as e:
            print(f"❌ Error in auto-download: {e}")
            return {"error": str(e)}
    
    def _download_video_enhanced(self, request_id: str, video_url: str, metadata: Dict) -> Dict[str, Any]:
        """Enhanced video download with better file organization."""
        try:
            import requests
            
            # Generate organized filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            user_id = metadata.get('user_id', 'unknown')[:8]
            description = metadata.get('description', 'video')
            
            # Clean description for filename
            clean_desc = "".join(c for c in description[:30] if c.isalnum() or c in (' ', '-', '_')).strip()
            clean_desc = clean_desc.replace(' ', '_')
            
            resolution = metadata.get('metadata', {}).get('resolution', '720p')
            aspect_ratio = metadata.get('aspect_ratio', '16-9').replace(':', '-')
            
            filename = f"{timestamp}_{user_id}_{clean_desc}_{resolution}_{aspect_ratio}_{request_id[:8]}.mp4"
            local_path = self.completed_dir / filename
            
            print(f"  📁 Saving to: {filename}")
            
            # Download with progress
            response = requests.get(video_url, stream=True, timeout=300)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            with open(local_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            print(f"  📊 Progress: {progress:.1f}%", end='\r')
            
            print(f"\n  ✅ Downloaded: {downloaded / (1024*1024):.1f} MB")
            
            # Create metadata file
            metadata_file = local_path.with_suffix('.json')
            with open(metadata_file, 'w') as f:
                json.dump({
                    "request_id": request_id,
                    "video_url": video_url,
                    "downloaded_at": datetime.now().isoformat(),
                    "original_metadata": metadata,
                    "file_size_bytes": downloaded,
                    "local_path": str(local_path)
                }, f, indent=2)
            
            return {
                "success": True,
                "local_path": str(local_path),
                "metadata_path": str(metadata_file),
                "file_size": downloaded
            }
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _save_session_data(self, session_data: Dict):
        """Save updated session data back to file."""
        try:
            session_id = session_data.get('session_id')
            if session_id:
                sessions_dir = Path("data/sessions")
                sessions_dir.mkdir(exist_ok=True)
                
                session_file = sessions_dir / f"session_{session_id}.json"
                with open(session_file, 'w') as f:
                    json.dump(session_data, f, indent=2, default=str)
        except Exception as e:
            print(f"⚠️  Error saving session data: {e}")
    
    def organize_video_library(self) -> Dict[str, Any]:
        """Organize the video library by user, date, and type."""
        print("🗂️  Organizing video library...")
        
        try:
            # Create organization structure
            organized_dir = self.base_video_dir / "organized"
            organized_dir.mkdir(exist_ok=True)
            
            # Get all video files
            video_files = list(self.completed_dir.glob("*.mp4"))
            
            organized_count = 0
            errors = []
            
            for video_file in video_files:
                try:
                    # Get metadata
                    metadata_file = video_file.with_suffix('.json')
                    if metadata_file.exists():
                        with open(metadata_file, 'r') as f:
                            metadata = json.load(f)
                        
                        original_metadata = metadata.get('original_metadata', {})
                        user_id = original_metadata.get('user_id', 'unknown')[:8]
                        created_date = original_metadata.get('created_at', '')[:10]  # YYYY-MM-DD
                        resolution = original_metadata.get('metadata', {}).get('resolution', '720p')
                        
                        # Create organized path
                        user_dir = organized_dir / user_id / created_date / resolution
                        user_dir.mkdir(parents=True, exist_ok=True)
                        
                        # Copy files
                        new_video_path = user_dir / video_file.name
                        new_metadata_path = user_dir / metadata_file.name
                        
                        if not new_video_path.exists():
                            shutil.copy2(video_file, new_video_path)
                            shutil.copy2(metadata_file, new_metadata_path)
                            organized_count += 1
                            print(f"  📁 Organized: {video_file.name} -> {user_id}/{created_date}/{resolution}/")
                    
                except Exception as e:
                    errors.append(f"Error organizing {video_file.name}: {e}")
            
            print(f"✅ Organized {organized_count} videos")
            if errors:
                print(f"⚠️  {len(errors)} errors occurred")
                for error in errors[:5]:  # Show first 5 errors
                    print(f"  - {error}")
            
            return {
                "success": True,
                "organized_count": organized_count,
                "errors": errors
            }
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_video_library_summary(self) -> Dict[str, Any]:
        """Get a comprehensive summary of the video library."""
        try:
            # Count files
            completed_videos = list(self.completed_dir.glob("*.mp4"))
            metadata_files = list(self.completed_dir.glob("*.json"))
            
            total_size = sum(f.stat().st_size for f in completed_videos)
            
            # Analyze by user and resolution
            user_stats = {}
            resolution_stats = {}
            
            for metadata_file in metadata_files:
                try:
                    with open(metadata_file, 'r') as f:
                        metadata = json.load(f)
                    
                    original = metadata.get('original_metadata', {})
                    user_id = original.get('user_id', 'unknown')[:8]
                    resolution = original.get('metadata', {}).get('resolution', 'unknown')
                    
                    user_stats[user_id] = user_stats.get(user_id, 0) + 1
                    resolution_stats[resolution] = resolution_stats.get(resolution, 0) + 1
                
                except Exception:
                    continue
            
            return {
                "total_videos": len(completed_videos),
                "total_size_mb": total_size / (1024 * 1024),
                "storage_path": str(self.completed_dir),
                "user_stats": user_stats,
                "resolution_stats": resolution_stats,
                "has_metadata": len(metadata_files)
            }
        
        except Exception as e:
            return {"error": str(e)}
    
    def cleanup_temp_files(self) -> Dict[str, Any]:
        """Clean up temporary files and old downloads."""
        print("🧹 Cleaning up temporary files...")
        
        try:
            cleaned_count = 0
            
            # Remove temp files
            temp_files = list(self.temp_dir.glob("*"))
            for temp_file in temp_files:
                temp_file.unlink()
                cleaned_count += 1
            
            print(f"✅ Cleaned {cleaned_count} temporary files")
            
            return {
                "success": True,
                "cleaned_count": cleaned_count
            }
        
        except Exception as e:
            return {"success": False, "error": str(e)}


def main():
    """Main function for video management operations."""
    print("🎬 Enhanced Video Manager for Veo3 Automation")
    print("=" * 50)
    
    try:
        manager = EnhancedVideoManager()
        
        # Get library summary
        print("\n📊 Current Video Library Status:")
        summary = manager.get_video_library_summary()
        if "error" not in summary:
            print(f"  - Total videos: {summary['total_videos']}")
            print(f"  - Total size: {summary['total_size_mb']:.1f} MB")
            print(f"  - Storage path: {summary['storage_path']}")
            print(f"  - User breakdown: {summary['user_stats']}")
            print(f"  - Resolution breakdown: {summary['resolution_stats']}")
        else:
            print(f"  ❌ Error: {summary['error']}")
        
        # Auto-download completed videos
        print("\n📥 Auto-downloading completed videos...")
        download_results = manager.auto_download_completed_videos()
        
        # Organize library
        if download_results.get("downloaded", 0) > 0:
            print("\n🗂️  Organizing library...")
            org_results = manager.organize_video_library()
        
        # Clean up
        print("\n🧹 Cleaning up...")
        cleanup_results = manager.cleanup_temp_files()
        
        print("\n✅ Video management completed successfully!")
        
    except Exception as e:
        print(f"❌ Error in video management: {e}")


if __name__ == "__main__":
    main()
