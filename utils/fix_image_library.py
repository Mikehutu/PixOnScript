#!/usr/bin/env python3
"""
Quick fix script to recover missing images in the session library.
This script will scan the filesystem and add missing images to the user session.
"""

import json
import os
from datetime import datetime
from pathlib import Path

def fix_image_library():
    """Fix the image library by recovering orphaned images"""
    
    # Get session file for admin user
    user_id = "8c6976e5b5410415"  # admin user
    session_id = "8573e22a-70d8-499e-afa2-7210bc868628"  # current session
    session_file = f"data/sessions/session_{session_id}_{user_id}.json"
    
    print(f"🔍 Looking for session file: {session_file}")
    
    if not os.path.exists(session_file):
        print(f"❌ Session file not found: {session_file}")
        return False
    
    # Load current session
    with open(session_file, 'r') as f:
        session_data = json.load(f)
    
    print(f"📊 Current session has {len(session_data.get('image_requests', []))} image requests")
    
    # Look for orphaned images in data/images/completed
    image_dir = "data/images/completed"
    
    if not os.path.exists(image_dir):
        print(f"❌ Image directory not found: {image_dir}")
        return False
    
    # Find all .jpg files
    image_files = [f for f in os.listdir(image_dir) if f.endswith('.jpg')]
    print(f"🖼️ Found {len(image_files)} image files:")
    for img in image_files:
        print(f"  - {img}")
        
    if not image_files:
        print("📄 No images to recover")
        return False
    
    # Create image requests for orphaned images
    if 'image_requests' not in session_data:
        session_data['image_requests'] = []
    
    recovered_count = 0
    
    for img_file in image_files:
        # Parse filename to extract info
        # Format: 20250903_213810_8c6976e5_fal_edit_0.jpg
        parts = img_file.split('_')
        if len(parts) >= 4:
            date_part = parts[0]
            time_part = parts[1]
            user_part = parts[2]
            
            # Create a request ID based on filename
            request_id = f"recovered_{img_file.split('.')[0]}"
            
            # Check if already in session
            existing = any(req.get('request_id') == request_id for req in session_data['image_requests'])
            if existing:
                print(f"  ⏭️  Already in session: {img_file}")
                continue
            
            # Create datetime from filename
            try:
                dt_str = f"{date_part}_{time_part}"
                created_at = datetime.strptime(dt_str, "%Y%m%d_%H%M%S").isoformat()
            except:
                created_at = datetime.now().isoformat()
            
            # Create image request entry
            image_request = {
                "request_id": request_id,
                "user_id": user_id,
                "session_id": session_id,
                "original_prompt": "Recovered image from filesystem",
                "image_url": f"file://data/images/completed/{img_file}",
                "local_image_path": f"data/images/completed/{img_file}",
                "status": "completed",
                "created_at": created_at,
                "updated_at": datetime.now().isoformat(),
                "metadata": {
                    "recovered": True,
                    "original_filename": img_file
                }
            }
            
            session_data['image_requests'].append(image_request)
            recovered_count += 1
            print(f"  ✅ Recovered: {img_file}")
    
    if recovered_count > 0:
        # Update session timestamp
        session_data['last_active'] = datetime.now().isoformat()
        
        # Save updated session
        with open(session_file, 'w') as f:
            json.dump(session_data, f, indent=2)
        
        print(f"\n🎉 Successfully recovered {recovered_count} images!")
        print(f"📁 Session updated: {session_file}")
        return True
    else:
        print("\n📄 No new images to recover")
        return False

if __name__ == "__main__":
    print("🔧 Image Library Recovery Tool")
    print("=" * 40)
    
    try:
        success = fix_image_library()
        if success:
            print("\n✅ Recovery completed successfully!")
        else:
            print("\n❌ Recovery failed or no images to recover")
    except Exception as e:
        print(f"\n❌ Error during recovery: {e}")
        import traceback
        traceback.print_exc()
