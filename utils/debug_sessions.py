#!/usr/bin/env python3
"""
Debug Session Loading

This script helps debug session loading issues in the Veo3 Automation system.
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def debug_session_loading():
    """Debug session loading and user session summary."""
    print("🔍 Debugging Session Loading...")
    
    try:
        from session_manager import SessionManager, create_user_id
        from agent import PromptAgent
        
        # Initialize session manager
        session_manager = SessionManager()
        
        # Test user ID creation
        test_username = "admin"
        user_id = create_user_id(test_username)
        print(f"📋 User ID for '{test_username}': {user_id}")
        
        # Check existing sessions
        sessions_dir = Path("data/sessions")
        if sessions_dir.exists():
            session_files = list(sessions_dir.glob("*.json"))
            print(f"📁 Found {len(session_files)} session files:")
            for session_file in session_files:
                print(f"  - {session_file.name}")
        
        # Test get_user_sessions
        print(f"\n🔍 Testing get_user_sessions for user_id: {user_id}")
        user_sessions = session_manager.get_user_sessions(user_id)
        print(f"📊 Found {len(user_sessions)} sessions for user")
        
        # Test get_user_session_summary
        print(f"\n🔍 Testing get_user_session_summary for user_id: {user_id}")
        session_summary = session_manager.get_user_session_summary(user_id)
        
        if session_summary:
            print("✅ Session summary loaded successfully!")
            print(f"📋 User ID: {session_summary.get('user_id')}")
            print(f"📋 Total sessions: {session_summary.get('total_sessions')}")
            print(f"📋 Video requests: {len(session_summary.get('video_requests', []))}")
            
            video_requests = session_summary.get('video_requests', [])
            for i, request in enumerate(video_requests):
                print(f"  📺 Video {i+1}: {request.get('status')} - {request.get('request_id', 'Unknown')[:12]}...")
        else:
            print("❌ Session summary returned None")
        
        # Test agent initialization
        print(f"\n🔍 Testing PromptAgent initialization...")
        agent = PromptAgent()
        agent.set_user(test_username)
        
        print(f"📋 Agent user_id: {agent.user_id}")
        print(f"📋 Agent user_session: {agent.user_session is not None}")
        
        if agent.user_session:
            print(f"📋 Session ID: {agent.user_session.session_id}")
            print(f"📋 Video requests in session: {len(agent.user_session.video_requests)}")
        
        # Test direct session manager call from agent
        if agent.user_id:
            print(f"\n🔍 Testing session manager call from agent...")
            summary_from_agent = agent.session_manager.get_user_session_summary(agent.user_id)
            if summary_from_agent:
                print("✅ Agent can access session summary!")
                print(f"📋 Video requests: {len(summary_from_agent.get('video_requests', []))}")
            else:
                print("❌ Agent cannot access session summary")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during debugging: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    debug_session_loading()
