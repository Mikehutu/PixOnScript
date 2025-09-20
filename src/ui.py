"""
Streamlit UI for PixONscript - Creative AI Generation Platform.

This module provides a user-friendly web interface for:
- Creating and editing images with AI (Nano Banana, Flux)
- Generating videos from text descriptions (Veo 3)
- Animating images into videos (Veo 3)
- Managing and downloading AI-generated content

The UI follows a step-by-step workflow with validation at each stage.
"""

import streamlit as st
import yaml
import time
import os
import sys
import json
import hashlib
import shutil
import base64
import requests
from datetime import datetime
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

# Add src to path for imports
import sys
sys.path.append(os.path.join(os.path.dirname(__file__)))

from agent import PromptAgent
from models import YAMLPromptSchema, AppConfig


def create_temp_image_directory():
    """Create temporary directory for uploaded images."""
    temp_dir = Path("data/temp_images")
    temp_dir.mkdir(parents=True, exist_ok=True)
    return temp_dir


def save_uploaded_image_locally(uploaded_file) -> tuple[str, str]:
    """
    Save uploaded image to temporary local storage and return local path and URL.
    
    Args:
        uploaded_file: Streamlit uploaded file object
        
    Returns:
        tuple: (local_file_path, accessible_url)
    """
    try:
        # Create temp directory if it doesn't exist
        temp_dir = create_temp_image_directory()
        
        # Generate unique filename using hash of file content
        file_content = uploaded_file.read()
        uploaded_file.seek(0)  # Reset file pointer
        
        file_hash = hashlib.md5(file_content).hexdigest()
        file_extension = uploaded_file.name.split('.')[-1].lower()
        filename = f"{file_hash}.{file_extension}"
        
        local_path = temp_dir / filename
        
        # Save file if it doesn't already exist
        if not local_path.exists():
            with open(local_path, 'wb') as f:
                f.write(file_content)
        
        # For Streamlit development server, we can use a relative path
        # In production, you'd use a proper web server or cloud storage
        relative_path = f"data/temp_images/{filename}"
        
        # Create accessible URL - for development, we'll use a local file server approach
        # Note: This is a simplified approach for development/testing
        accessible_url = create_local_image_url(str(local_path))
        
        return str(local_path), accessible_url
        
    except Exception as e:
        st.error(f"Failed to save uploaded image: {e}")
        return None, None


def create_local_image_url(local_path: str) -> str:
    """
    Create a publicly accessible URL for a local image file.
    
    For development/testing, we'll use Streamlit's built-in file serving.
    In production, you'd upload to cloud storage or use a proper file server.
    
    Args:
        local_path: Path to the local image file
        
    Returns:
        str: Accessible URL for the image
    """
    # For Streamlit apps, we can use the file directly
    # This is a development solution - in production you'd use proper hosting
    
    # Convert to absolute path for better compatibility
    abs_path = os.path.abspath(local_path)
    
    # For now, return the local path - we'll handle this in the image display
    # In a real deployment, you'd upload to S3, Cloudinary, etc.
    return f"file://{abs_path}"


def serve_local_image_for_fal(local_path: str) -> str:
    """
    Create a temporarily accessible URL for FAL.ai to access the image.
    
    This is where you'd integrate with a cloud storage service in production.
    For testing, we'll use a workaround.
    
    Args:
        local_path: Path to the local image file
        
    Returns:
        str: Temporarily accessible URL
    """
    # DEVELOPMENT SOLUTION: Use a free image hosting service API
    # In production, use your own cloud storage (AWS S3, Google Cloud Storage, etc.)
    
    try:
        # Option 1: Use Streamlit's session state to serve the image
        # This is a hack for development - not recommended for production
        if 'temp_image_urls' not in st.session_state:
            st.session_state.temp_image_urls = {}
        
        # Generate a unique key for this image
        file_hash = hashlib.md5(local_path.encode()).hexdigest()
        
        # Store the image data in session state (development only!)
        with open(local_path, 'rb') as f:
            image_data = f.read()
        
        st.session_state.temp_image_urls[file_hash] = {
            'data': image_data,
            'path': local_path,
            'created_at': datetime.now()
        }
        
        # For development, we'll need to implement a different approach
        # Let's use a placeholder URL and handle it in the submission process
        return f"temp_image://{file_hash}"
        
    except Exception as e:
        st.error(f"Failed to create accessible URL: {e}")
        return None


def cleanup_old_temp_images(max_age_hours: int = 24):
    """Clean up old temporary images to save disk space."""
    try:
        temp_dir = Path("data/temp_images")
        if not temp_dir.exists():
            return
        
        current_time = datetime.now()
        for image_file in temp_dir.glob("*"):
            if image_file.is_file():
                file_age = current_time - datetime.fromtimestamp(image_file.stat().st_mtime)
                if file_age.total_seconds() > max_age_hours * 3600:
                    image_file.unlink()
                    
    except Exception as e:
        st.warning(f"Failed to cleanup temp images: {e}")


def upload_to_imgbb(image_path: str, api_key: str = None) -> str:
    """
    Upload image to ImgBB (free image hosting service) for public access.
    
    Args:
        image_path: Path to the local image file
        api_key: ImgBB API key (optional, can use environment variable)
        
    Returns:
        str: Public URL of uploaded image, or None if failed
    """
    try:
        import requests
        import base64
        
        # Get API key from environment or parameter
        if not api_key:
            api_key = os.getenv("IMGBB_API_KEY")
        
        if not api_key:
            return None
        
        # Read and encode image
        with open(image_path, 'rb') as f:
            image_data = f.read()
        
        # Encode to base64
        image_b64 = base64.b64encode(image_data).decode('utf-8')
        
        # Upload to ImgBB
        url = "https://api.imgbb.com/1/upload"
        payload = {
            'key': api_key,
            'image': image_b64,
            'expiration': 3600  # 1 hour expiration for temporary use
        }
        
        response = requests.post(url, data=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                return result['data']['url']
        
        return None
        
    except Exception as e:
        st.warning(f"ImgBB upload failed: {e}")
        return None


def upload_to_free_hosting(image_path: str) -> str:
    """
    Try to upload image to a free hosting service automatically.
    
    Args:
        image_path: Path to the local image file
        
    Returns:
        str: Public URL of uploaded image, or None if all services fail
    """
    # Try ImgBB first
    imgbb_url = upload_to_imgbb(image_path)
    if imgbb_url:
        return imgbb_url
    
    # Could add other free services here as fallbacks
    # For now, just return None to fall back to manual upload
    return None


def display_logo(width=200, use_sidebar=False):
    """Display the PixONscript logo consistently across the app."""
    try:
        if use_sidebar:
            st.sidebar.image("logo.png", width=width, use_container_width=False)
        else:
            st.image("logo.png", width=width, use_container_width=False)
        return True
    except Exception as e:
        # Logo file not found or other error
        return False


def setup_page_config():
    """Configure Streamlit page settings."""
    st.set_page_config(
        page_title="PixONscript - Creative AI Platform",
        page_icon="🎨",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Hide fullscreen button on all images globally
    st.markdown(
        """
        <style>
        /* Hide all element toolbars (fullscreen buttons) globally */
        div[data-testid="stElementToolbar"] {
            display: none !important;
        }
        
        /* Hide fullscreen buttons specifically on images */
        div[data-testid="stImage"] div[data-testid="stElementToolbar"] {
            display: none !important;
        }
        
        /* Hide in sidebar */
        .stSidebar div[data-testid="stElementToolbar"] {
            display: none !important;
        }
        
        /* Hide fullscreen button */
        button[data-testid="stBaseButton-elementToolbar"] {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )


def check_persistent_auth() -> bool:
    """Check if user has persistent authentication."""
    try:
        # Check if running from desktop app (no auth required)
        if os.getenv("VEO3_DESKTOP_MODE") == "true":
            return True
            
        # Check for auth token in URL parameters
        query_params = st.query_params
        if query_params.get("auth") == "true":
            return True
            
        # Could add cookie checking here in the future
        return False
    except:
        return False


def get_persistent_username() -> str:
    """Get persistent username if available."""
    try:
        # If running from desktop app, use default username
        if os.getenv("VEO3_DESKTOP_MODE") == "true":
            return "desktop_user"
            
        query_params = st.query_params
        return query_params.get("user", None)
    except:
        return None


def set_persistent_auth(username: str):
    """Set persistent authentication for the user."""
    try:
        # Set URL parameters to maintain auth state
        st.query_params["auth"] = "true"
        st.query_params["user"] = username
    except:
        pass


def initialize_session_state():
    """Initialize Streamlit session state variables."""
    
    # Check for persistent authentication first
    if "authenticated" not in st.session_state:
        # Try to restore authentication from query params or cookies
        st.session_state.authenticated = check_persistent_auth()
    
    if "username" not in st.session_state:
        st.session_state.username = get_persistent_username()
    
    if "agent" not in st.session_state:
        st.session_state.agent = None
    
    if "current_step" not in st.session_state:
        st.session_state.current_step = "input"
    
    if "generated_yaml" not in st.session_state:
        st.session_state.generated_yaml = None
    
    if "final_yaml" not in st.session_state:
        st.session_state.final_yaml = None
    
    if "video_request_id" not in st.session_state:
        st.session_state.video_request_id = None
    
    if "generation_status" not in st.session_state:
        st.session_state.generation_status = None
    
    # Session management state
    if "video_history" not in st.session_state:
        st.session_state.video_history = []
    
    if "active_videos" not in st.session_state:
        st.session_state.active_videos = []
    
    if "show_analytics" not in st.session_state:
        st.session_state.show_analytics = False
    
    if "show_video_library" not in st.session_state:
        st.session_state.show_video_library = False


def authenticate_user():
    """Handle user authentication."""
    # Add logo at the top
    try:
        st.image("logo.png", width=300, use_container_width=False)
    except:
        pass  # Logo not found, continue without it
    
    st.title("🎨 PixONscript - Creative AI Platform")
    st.subheader("Authentication Required")
    
    # Debug info (remove in production)
    with st.expander("🔧 Debug Info"):
        valid_user = os.getenv("STREAMLIT_AUTH_USER", "admin")
        valid_pass = os.getenv("STREAMLIT_AUTH_PASS", "password")
        st.write(f"Expected username: `{valid_user}`")
        st.write(f"Expected password: `{valid_pass}`")
    
    with st.form("auth_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
        
        if submitted:
            # Get credentials from environment or use defaults
            valid_user = os.getenv("STREAMLIT_AUTH_USER", "admin")
            valid_pass = os.getenv("STREAMLIT_AUTH_PASS", "password")
            
            if username == valid_user and password == valid_pass:
                st.session_state.authenticated = True
                st.session_state.username = username  # Store username for session management
                
                # Set persistent authentication
                set_persistent_auth(username)
                
                st.success("✅ Authentication successful!")
                st.rerun()
            else:
                st.error("❌ Invalid credentials")
                st.error(f"Expected: {valid_user}/{valid_pass}, Got: {username}/{password}")


def initialize_agent():
    """Initialize the PromptAgent with configuration and user context."""
    if st.session_state.agent is None:
        try:
            # Check if API keys are available
            brave_key = os.getenv("BRAVE_API_KEY", "")
            fal_key = os.getenv("FAL_KEY", "")
            
            if not brave_key or not fal_key:
                st.warning("⚠️ API keys not found in environment. Web search and video generation will be limited.")
            
            # Get username from session state for user ID creation
            username = st.session_state.get("username", "anonymous")
            
            st.session_state.agent = PromptAgent()
            st.session_state.agent.set_user(username)
            
            # Load user's video history and trigger auto-download
            try:
                st.session_state.video_history = st.session_state.agent.get_user_video_history()
                st.session_state.active_videos = st.session_state.agent.get_active_video_requests()
                
                # Auto-download any completed videos that aren't downloaded yet
                import sys
                sys.path.append('.')
                try:
                    from utils.video_manager import EnhancedVideoManager
                    manager = EnhancedVideoManager()
                    download_results = manager.auto_download_completed_videos(st.session_state.agent.user_id)
                    
                    # Log download results for debugging
                    if download_results.get('downloaded', 0) > 0:
                        st.success(f"📥 Auto-downloaded {download_results['downloaded']} completed videos")
                    
                except ImportError:
                    pass  # video_manager not available
                except Exception as video_err:
                    st.warning(f"Video auto-download failed: {video_err}")
                    
            except Exception as history_err:
                st.warning(f"Could not load video history: {history_err}")
                st.session_state.video_history = []
                st.session_state.active_videos = []
            
            return True
        except Exception as e:
            st.error(f"❌ Failed to initialize agent: {e}")
            return False
    return True


def show_sidebar():
    """Enhanced sidebar with collapsible sections for better organization."""
    # Add logo to sidebar
    try:
        st.sidebar.image("logo.png", width=150, use_container_width=False)
    except:
        pass  # Logo not found, continue without it
    
    st.sidebar.title("🎨 PixONscript")
    
    # Show desktop mode indicator if running from desktop app
    if os.getenv("VEO3_DESKTOP_MODE") == "true":
        st.sidebar.success("🖥️ Desktop Mode - No login required")
    
    # Quick Dashboard Access (Always visible)
    st.sidebar.markdown("### 🚀 Quick Access")
    
    col1, col2 = st.sidebar.columns(2)
    with col1:
        if st.button("📊 Dashboard", key="sidebar_dashboard", use_container_width=True):
            st.session_state.current_step = "status"
            st.rerun()
    
    with col2:
        if st.button("� New Creation", key="sidebar_new_creation", use_container_width=True):
            st.session_state.current_step = "input"
            st.session_state.video_request_id = None
            st.rerun()
    
    # Collapsible Workflow Steps
    with st.sidebar.expander("📋 Workflow Steps", expanded=True):
        # Show appropriate steps based on video type
        current_video_type = st.session_state.user_inputs.get("video_type", "text-to-video") if hasattr(st.session_state, 'user_inputs') and st.session_state.user_inputs else "text-to-video"
        
        if current_video_type == "image-to-video":
            steps = [
                ("input", "📝 Setup Animation"),
                ("generate_image_prompt", "🎬 Enhance Prompt"),
                ("review_image_prompt", "📝 Review Prompt"),
                ("submit_image_video", "🚀 Generate Video"),
                ("status", "📊 Dashboard & Status")
            ]
        elif current_video_type == "image-editing":
            steps = [
                ("input", "🎨 Image Request"),
                ("process_image_editing", "⚡ Process Images"),
                ("status", "📊 Dashboard & Status")
            ]
        else:
            steps = [
                ("input", "📝 Describe Video"),
                ("generate", "🤖 Generate Prompt"),
                ("review", "📝 Review & Edit"),
                ("submit", "🚀 Generate Video"),
                ("status", "📊 Dashboard & Status")
            ]
        
        for step_id, step_name in steps:
            if st.session_state.current_step == step_id:
                st.markdown(f"**▶️ {step_name}**")
            else:
                st.markdown(f"   {step_name}")
    
    # Collapsible API Limits & Costs
    with st.sidebar.expander("💰 Pricing & Limits"):
        st.markdown("### ⚠️ FAL.ai Veo3 Limits")
        st.markdown("- **Duration:** 8 seconds only")
        st.markdown("- **Resolutions:** 720p, 1080p")
        st.markdown("- **Aspect Ratios:** 16:9, 9:16, 1:1")
        
        st.markdown("### 💰 Cost Optimization")
        st.markdown("- **720p:** Standard cost")
        st.markdown("- **1080p:** ~50% more credits")
        st.markdown("- **No Audio:** 33% savings")
        st.markdown("- **Fast Mode:** 60-80% savings!")
        
        st.markdown("### 🎨 Image Editing Costs")
        st.markdown("- **Edit Images:** ~$0.05-0.15 each")
        st.markdown("- **Create Images:** ~$0.10-0.25 each")
        st.markdown("- **Multiple Variations:** Linear scaling")
        st.markdown("- **High Resolution:** Premium quality")
        
        st.markdown("### 📊 Quality Comparison")
        st.markdown("- **Standard:** Highest quality, premium cost")
        st.markdown("- **Fast:** Good quality, major savings")

    # Collapsible Fast Mode Details
    with st.sidebar.expander("💡 Fast Mode Details"):
        st.markdown("""
        **Fast Mode Benefits:**
        - Text-to-Video: $0.25/sec (no audio), $0.40/sec (audio)
        - Image-to-Video: $0.27/sec (no audio), $0.40/sec (audio)
        - Image Editing: ~$0.05-0.15 per image
        - Image Creation: ~$0.10-0.25 per image
        - Faster processing time
        - Good quality for most use cases
        
        **Best for:** Prototyping, social media, budget projects
        """)
    # Current Video Status (Always visible if exists)
    if st.session_state.video_request_id:
        st.sidebar.divider()
        st.sidebar.markdown("### 🎬 Current Video")
        
        try:
            # Quick status check - only if we have a valid request_id
            if st.session_state.video_request_id:
                status_result = st.session_state.agent.check_video_status(st.session_state.video_request_id)
                current_status = status_result.get('status', 'unknown')
                
                status_icons = {
                    'processing': '🟡 Processing',
                    'completed': '🟢 Ready!',
                    'failed': '🔴 Failed',
                    'submitted': '🟡 Queued'
                }
            
            st.sidebar.markdown(f"**{status_icons.get(current_status, '⚪ Unknown')}**")
            st.sidebar.markdown(f"ID: `{st.session_state.video_request_id[:12]}...`")
            
            if current_status == 'completed':
                st.sidebar.success("✅ Video ready for download!")
                if st.sidebar.button("📥 Go to Download", use_container_width=True):
                    st.session_state.current_step = "status"
                    st.rerun()
            elif current_status == 'processing':
                st.sidebar.info("⏳ Still processing...")
                if st.sidebar.button("🔄 Check Status", use_container_width=True):
                    st.session_state.current_step = "status"
                    st.rerun()
            elif current_status == 'failed':
                st.sidebar.error("❌ Generation failed")
                if st.sidebar.button("🔧 Troubleshoot", use_container_width=True):
                    st.session_state.current_step = "status"
                    st.rerun()
        
        except Exception as e:
            st.sidebar.error(f"❌ Status check failed: {str(e)}")
    
    # Collapsible Queue Manager
    if st.session_state.agent:
        with st.sidebar.expander("🗂️ Queue Manager"):
            # Quick stats
            try:
                if st.session_state.agent.user_session:
                    session_data = st.session_state.agent.session_manager.get_user_session_summary(
                        st.session_state.agent.user_id
                    )
                    
                    if session_data:
                        video_requests = session_data.get('video_requests', [])
                        active_count = len([v for v in video_requests if v.get('status') in ['processing', 'submitted', 'queued']])
                        completed_count = len([v for v in video_requests if v.get('status') == 'completed'])
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("Active", active_count)
                        with col2:
                            st.metric("Done", completed_count)
                    
                    # Recent activity
                    if video_requests:
                        st.sidebar.markdown("**Recent:**")
                        recent_videos = sorted(video_requests, 
                                             key=lambda x: x.get('created_at', ''), 
                                             reverse=True)[:3]
                        
                        for video in recent_videos:
                            status_icon = {
                                'completed': '🟢',
                                'failed': '🔴',
                                'processing': '🟡'
                            }.get(video.get('status'), '⚪')
                            
                            description = video.get('description', 'Unknown')[:25]
                            st.sidebar.markdown(f"{status_icon} {description}...")
                    
                    # Quick access to full dashboard
                    if st.sidebar.button("📊 Full Dashboard", use_container_width=True):
                        st.session_state.current_step = "status"
                        st.rerun()
            except Exception as e:
                st.sidebar.caption(f"Queue info unavailable: {str(e)}")
    
    # System Status
    with st.sidebar.expander("🔧 System Status"):
        # Check API keys
        fal_key = os.getenv("FAL_KEY", "")
        if fal_key:
            st.markdown("🟢 **FAL.ai API:** Connected")
        else:
            st.markdown("🔴 **FAL.ai API:** Missing key")
        
        # Brave Search API
        brave_key = os.getenv("BRAVE_API_KEY", "")
        if brave_key:
            st.markdown("🟢 **Brave Search API:** Connected")
        else:
            st.markdown("🟡 **Brave Search API:** Optional")
        
        # IMGBB API
        imgbb_key = os.getenv("IMGBB_API_KEY", "")
        if imgbb_key:
            st.markdown("🟢 **IMGBB API:** Connected")
        else:
            st.markdown("🟡 **IMGBB API:** Optional")
        
        # OpenRouter/LLM API
        openrouter_key = os.getenv("OPENROUTER_API_KEY", "")
        llm_model = os.getenv("LLM_MODEL", "Not specified")
        if openrouter_key:
            st.markdown("🟢 **LLM API:** Connected")
            st.markdown(f"   📋 **Model:** {llm_model}")
        else:
            st.markdown("🟡 **LLM API:** Optional")
            if llm_model != "Not specified":
                st.markdown(f"   📋 **Model:** {llm_model} (No API key)")
        
        # Environment info
        st.markdown("---")
        environment = os.getenv("ENVIRONMENT", "development")
        debug_mode = os.getenv("DEBUG", "False").lower() == "true"
        st.markdown(f"🌐 **Environment:** {environment.title()}")
        if debug_mode:
            st.markdown("🐛 **Debug Mode:** Enabled")
        else:
            st.markdown("🔒 **Debug Mode:** Disabled")
    
    # User info
    if st.session_state.username:
        st.sidebar.markdown(f"**User:** {st.session_state.username}")
    
    if st.sidebar.button("🚪 Logout"):
        # Clear session state
        st.session_state.authenticated = False
        st.session_state.username = None
        st.session_state.agent = None
        
        # Clear persistent authentication
        try:
            if "auth" in st.query_params:
                del st.query_params["auth"]
            if "user" in st.query_params:
                del st.query_params["user"]
        except:
            pass
            
        st.rerun()


def step_input_preferences():
    """Step 1: Collect user input and preferences."""
    # Add logo at the top
    try:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.image("logo.png", width=200, use_container_width=False)
    except:
        pass  # Logo not found, continue without it
    
    st.title("🎨 PixONscript - Creative AI Platform")
    st.subheader("Step 1: Choose Your Creative AI Tool")
    
    st.markdown("**Create images, edit visuals, and generate AI videos with multiple AI models**")
    
    # AI tool selection
    st.markdown("### 🎯 AI Creation Tools")
    video_type = st.radio(
        "Select AI tool:",
        ["Text-to-Video (Veo 3)", "Image-to-Video (Veo 3)", "Image Editing (Nano Banana)"],
        index=0,
        help="Choose whether to generate videos from text, animate existing images, or edit/create images"
    )
    
    # Convert display names back to internal values
    if video_type == "Text-to-Video (Veo 3)":
        video_type = "Text-to-Video"
    elif video_type == "Image-to-Video (Veo 3)":
        video_type = "Image-to-Video"
    elif video_type == "Image Editing (Nano Banana)":
        video_type = "Image Editing"
    
    if video_type == "Text-to-Video":
        _show_text_to_video_inputs()
    elif video_type == "Image-to-Video":
        _show_image_to_video_inputs()
    else:
        _show_image_editing_inputs()


def _show_text_to_video_inputs():
    """Show inputs for text-to-video generation."""
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 📝 Video Description")
        description = st.text_area(
            "Describe the video you want to create:",
            placeholder="Example: Create a dynamic product showcase video of a new smartphone featuring its camera capabilities, sleek design, and user interface in a modern tech environment",
            height=120,
            help="Be specific about the product, actions, and desired visual style. The system will use this to generate a detailed prompt."
        )
        
        st.markdown("### 🎨 Style Preferences (Optional)")
        style_preferences = st.text_input(
            "Additional style preferences:",
            placeholder="Example: cinematic lighting, premium feel, close-up details",
            help="Add specific visual style preferences to customize the look and feel"
        )
        
        _show_common_video_settings()
        _show_advanced_options()
        _show_research_options()
        
        # Store inputs in session state
        if st.button("🚀 Generate Video Prompt", type="primary", use_container_width=True, key="text_generate_prompt"):
            if description.strip():
                st.session_state.user_inputs = {
                    "video_type": "text-to-video",
                    "description": description,
                    "style_preferences": style_preferences,
                    "duration": 8,
                    "aspect_ratio": st.session_state.get("aspect_ratio", "16:9"),
                    "resolution": st.session_state.get("resolution", "720p"),
                    "generate_audio": st.session_state.get("generate_audio", True),
                    "enhance_prompt": st.session_state.get("enhance_prompt", False),
                    "negative_prompt": st.session_state.get("negative_prompt", ""),
                    "seed": st.session_state.get("seed"),
                    "enable_web_search": st.session_state.get("enable_web_search", True),
                    "uploaded_files": st.session_state.get("uploaded_files", []),
                    "data_sources": ["web"] if st.session_state.get("enable_web_search", True) else [],
                    "use_fast_mode": st.session_state.get("use_fast_mode", False)
                }
                st.session_state.current_step = "generate"
                st.rerun()
            else:
                st.error("Please provide a video description")
    
    with col2:
        _show_text_to_video_sidebar()


def _show_image_to_video_inputs():
    """Show inputs for image-to-video generation."""
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 🖼️ Input Image")
        st.info("📋 **Image Requirements:** Upload an image in 16:9 aspect ratio, 720p or higher resolution for best results.")
        
        # Image upload options
        upload_method = st.radio(
            "How would you like to provide the image?",
            ["Upload Image File", "Select from Image Library", "Provide Image URL"],
            help="Upload a new file, select from your saved images, or provide a URL to an existing image"
        )
        
        image_url = None
        image_description = None
        
        if upload_method == "Select from Image Library":
            # Get user's image library
            try:
                if st.session_state.agent.user_session:
                    session_data = st.session_state.agent.session_manager.get_user_session_summary(
                        st.session_state.agent.user_id
                    )
                    
                    if session_data:
                        image_requests = session_data.get('image_requests', [])
                        completed_images = [img for img in image_requests if img.get('status') == 'completed' and img.get('output_image_urls')]
                        
                        if completed_images:
                            st.markdown("**📚 Select from your Image Library:**")
                            
                            # Create a selection interface
                            selected_image_info = None
                            
                            # Show images in a grid for selection
                            cols_per_row = 3
                            for i in range(0, len(completed_images), cols_per_row):
                                cols = st.columns(cols_per_row)
                                
                                for j, col in enumerate(cols):
                                    img_idx = i + j
                                    if img_idx < len(completed_images):
                                        img_req = completed_images[img_idx]
                                        
                                        with col:
                                            # Show first image from the request
                                            img_url = img_req['output_image_urls'][0]
                                            
                                            try:
                                                st.image(img_url, caption=f"Request {img_req.get('request_id', 'Unknown')[:8]}...", use_container_width=True)
                                                
                                                # Operation and description info
                                                operation = img_req.get('operation', 'unknown')
                                                editing_intent = img_req.get('editing_intent', 'unknown')
                                                st.caption(f"**{operation.title()}** ({editing_intent})")
                                                
                                                # Selection button
                                                if st.button(f"✅ Select Image", key=f"select_img_{img_idx}", use_container_width=True):
                                                    selected_image_info = img_req
                                                    st.session_state.selected_library_image = img_req
                                                    st.rerun()
                                                    
                                            except Exception as e:
                                                st.error(f"Error loading image: {e}")
                            
                            # Show selected image details
                            if hasattr(st.session_state, 'selected_library_image') and st.session_state.selected_library_image:
                                selected_img = st.session_state.selected_library_image
                                st.success("✅ **Image Selected from Library**")
                                
                                # Display selected image
                                selected_url = selected_img['output_image_urls'][0]
                                st.image(selected_url, caption="Selected Image for Animation", use_container_width=True)
                                
                                # Set the image URL
                                image_url = selected_url
                                
                                # Auto-fill description if available
                                if selected_img.get('description'):
                                    image_description = selected_img['description']
                                    st.info(f"📝 **Auto-filled description:** {image_description}")
                                
                                # Allow users to clear selection
                                if st.button("🔄 Choose Different Image", key="clear_library_selection"):
                                    if hasattr(st.session_state, 'selected_library_image'):
                                        delattr(st.session_state, 'selected_library_image')
                                    st.rerun()
                        else:
                            st.info("📚 **No images in your library yet.**")
                            st.markdown("💡 **Tip:** Create or edit some images first, then you can select them here for video animation!")
                            
                            # Quick link to image editing
                            if st.button("🎨 Go to Image Creation/Editing", key="goto_image_editing"):
                                st.session_state.current_step = "image_editing"
                                st.rerun()
                    else:
                        st.warning("⚠️ Unable to load image library data")
                else:
                    st.error("❌ User session not available")
            except Exception as e:
                st.error(f"❌ Error loading image library: {e}")
                
        elif upload_method == "Upload Image File":
            uploaded_file = st.file_uploader(
                "Choose an image file:",
                type=['png', 'jpg', 'jpeg', 'webp'],
                help="Supported formats: PNG, JPG, JPEG, WebP"
            )
            
            if uploaded_file is not None:
                # Display the uploaded image
                st.image(uploaded_file, caption="Uploaded Image", use_container_width=True)
                
                # NEW: Automatically save to local temporary storage
                with st.spinner("🔄 Processing uploaded image..."):
                    local_path, temp_url = save_uploaded_image_locally(uploaded_file)
                
                if local_path and temp_url:
                    st.success("✅ **Image uploaded successfully!**")
                    st.info(f"📁 **Saved locally:** `{local_path}`")
                    
                    # Try automatic upload to free hosting service
                    with st.spinner("🌐 Attempting automatic upload to public hosting..."):
                        public_url = upload_to_free_hosting(local_path)
                    
                    if public_url:
                        # Success! Automatic upload worked
                        st.success("🎉 **Automatic upload successful!**")
                        st.info(f"🌐 **Public URL:** {public_url}")
                        image_url = public_url
                        st.warning("� **Development Mode Limitation:**")
                        st.markdown("""
                        **Current Status:** Your image has been saved locally, but for FAL.ai to access it, 
                        we need to make it publicly accessible. 
                        
                        **Quick Solutions:**
                        1. **Manual Upload:** Upload the saved image to [Imgur](https://imgur.com) or [Cloudinary](https://cloudinary.com) and paste the URL below
                        2. **Production:** In production, this would automatically upload to cloud storage
                        
                        **Saved File Location:** `{temp_url.split(':')[1]}`
                        """)
                        
                        image_url = st.text_input(
                            "🌐 Image URL (paste after uploading to hosting service):",
                            placeholder="https://i.imgur.com/your-image.jpg",
                            help="Upload the saved image file to a hosting service and paste the URL here",
                            key="manual_image_url"
                        )
                    else:
                        # Future: When we implement proper cloud storage
                        image_url = temp_url
                        st.success(f"🌐 **Public URL created:** {image_url}")
                else:
                    st.error("❌ Failed to process uploaded image. Please try again or use the URL option.")
                    image_url = None
        else:
            image_url = st.text_input(
                "Image URL:",
                placeholder="https://example.com/your-image.jpg",
                help="Provide a direct URL to the image you want to animate"
            )
            
            if image_url:
                try:
                    st.image(image_url, caption="Input Image", use_container_width=True)
                except Exception as e:
                    st.error(f"Could not load image from URL: {e}")
        
        # Image description (optional but helpful)
        st.markdown("### 📄 Image Description (Optional)")
        
        # Pre-fill description if image was selected from library
        default_description = ""
        if hasattr(st.session_state, 'selected_library_image') and st.session_state.selected_library_image:
            default_description = st.session_state.selected_library_image.get('description', '')
            if default_description:
                st.info(f"📝 **Auto-filled from library:** {default_description}")
        
        image_description = st.text_area(
            "Describe what's in the image:",
            value=default_description,
            placeholder="Example: A person sitting at a desk with a laptop, professional office environment, natural lighting",
            height=80,
            help="Describing the image content helps generate better animation prompts. This was auto-filled from your image library if available."
        )
        
        st.markdown("### 🎬 Animation Description")
        animation_prompt = st.text_area(
            "Describe how you want the image to be animated:",
            placeholder="Example: The person looks up from the laptop, smiles at the camera, and gives a thumbs up. Subtle breathing and natural movement.",
            height=120,
            help="Describe the motion, actions, and animation you want to see in the video"
        )
        
        st.markdown("### 🎨 Animation Style (Optional)")
        style_preferences = st.text_input(
            "Animation style preferences:",
            placeholder="Example: natural movement, cinematic, smooth transitions",
            help="Specify the style of animation you prefer"
        )
        
        _show_image_to_video_settings()
        
        # Store inputs in session state
        if st.button("🎬 Generate Animated Video", type="primary", use_container_width=True, key="text_generate_video"):
            if animation_prompt.strip() and image_url:
                st.session_state.user_inputs = {
                    "video_type": "image-to-video",
                    "image_url": image_url,
                    "image_description": image_description,
                    "animation_prompt": animation_prompt,
                    "style_preferences": style_preferences,
                    "duration": 8,  # Fixed for Veo3
                    "generate_audio": st.session_state.get("generate_audio", True),
                    "enhance_prompt": st.session_state.get("enhance_prompt", False),
                    "use_fast_mode": st.session_state.get("use_fast_mode", False)
                }
                st.session_state.current_step = "generate_image_prompt"
                st.rerun()
            else:
                if not animation_prompt.strip():
                    st.error("Please provide an animation description")
                if not image_url:
                    st.error("Please provide an image URL")
    
    with col2:
        _show_image_to_video_sidebar()


def _show_image_editing_inputs():
    """Show inputs for image editing and creation."""
    st.markdown("### 🎨 Image Editing & Creation")
    st.markdown("Create or edit images that can be used for video generation.")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Operation type selection
        operation_type = st.radio(
            "Select operation:",
            ["Create New Image", "Edit Existing Image"],
            help="Choose whether to create a new image from text or edit an existing image"
        )
        
        if operation_type == "Create New Image":
            _show_image_creation_inputs()
        else:
            _show_image_editing_operation_inputs()
    
    with col2:
        _show_image_editing_sidebar()


def _show_image_creation_inputs():
    """Show inputs for creating new images."""
    st.markdown("#### 🆕 Create New Image")
    
    # Image description
    image_prompt = st.text_area(
        "Describe the image you want to create:",
        placeholder="Example: A professional product shot of a smartphone on a clean white background with soft lighting and minimal shadows, advertising style",
        height=120,
        help="Describe the image you want to create in detail"
    )
    
    # Number of images
    num_images = st.slider(
        "Number of images to generate:",
        min_value=1,
        max_value=4,
        value=1,
        help="Generate multiple variations of the same prompt"
    )
    
    # Output format
    output_format = st.selectbox(
        "Output format:",
        ["jpeg", "png"],
        help="Choose the output format for your images"
    )
    
    # Create image button
    if st.button("🎨 Create Image", type="primary", use_container_width=True, key="create_image"):
        if image_prompt.strip():
            st.session_state.user_inputs = {
                "video_type": "image-editing",
                "operation": "create",
                "prompt": image_prompt,
                "num_images": num_images,
                "output_format": output_format,
                "prepare_for_veo3": True
            }
            st.session_state.current_step = "process_image_editing"
            st.rerun()
        else:
            st.error("Please provide an image description")


def _show_image_editing_operation_inputs():
    """Show inputs for editing existing images."""
    st.markdown("#### ✏️ Edit Existing Image")
    
    # Image input options
    image_input_method = st.radio(
        "How would you like to provide the image?",
        ["Upload File", "Provide URL"]
    )
    
    image_urls = []
    
    if image_input_method == "Upload File":
        uploaded_files = st.file_uploader(
            "Upload image(s) to edit:",
            type=['png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'],
            accept_multiple_files=True,
            help="Upload one or more images to edit"
        )
        
        if uploaded_files:
            for uploaded_file in uploaded_files:
                # Save uploaded file and get both local path and display URL
                local_path, display_url = save_uploaded_image_locally(uploaded_file)
                if local_path:
                    # Use the local path for API calls - the service will handle conversion to data URI
                    image_urls.append(local_path)
                    st.success(f"✅ Image uploaded: {uploaded_file.name}")
                    # Display the image for user confirmation
                    try:
                        st.image(local_path, caption=uploaded_file.name, width=200)
                    except Exception as e:
                        st.warning(f"Could not preview {uploaded_file.name}: {e}")
    
    else:  # Provide URL
        url_input = st.text_area(
            "Image URLs (one per line):",
            placeholder="https://example.com/image1.jpg\nhttps://example.com/image2.jpg",
            help="Provide URLs of images you want to edit, one per line"
        )
        
        if url_input.strip():
            image_urls = [url.strip() for url in url_input.strip().split('\n') if url.strip()]
    
    # Editing prompt
    editing_prompt = st.text_area(
        "Describe the changes you want to make:",
        placeholder="Example: Make the background more vibrant, add professional lighting, enhance the colors to look more appealing for advertising",
        height=120,
        help="Describe what changes you want to make to the image(s)"
    )
    
    # Editing intent
    editing_intent = st.selectbox(
        "Editing intent:",
        ["enhance", "transform", "style", "product", "brand", "cinematic"],
        help="Choose the type of editing you want to apply"
    )
    
    # Number of outputs per image
    num_images = st.slider(
        "Number of variations per image:",
        min_value=1,
        max_value=4,
        value=1,
        help="Generate multiple variations for each input image"
    )
    
    # Output format
    output_format = st.selectbox(
        "Output format:",
        ["jpeg", "png"],
        help="Choose the output format for edited images"
    )
    
    # Edit image button
    if st.button("✏️ Edit Images", type="primary", use_container_width=True, key="edit_images"):
        if editing_prompt.strip() and image_urls:
            st.session_state.user_inputs = {
                "video_type": "image-editing",
                "operation": "edit",
                "prompt": editing_prompt,
                "image_urls": image_urls,
                "editing_intent": editing_intent,
                "num_images": num_images,
                "output_format": output_format,
                "prepare_for_veo3": True
            }
            st.session_state.current_step = "process_image_editing"
            st.rerun()
        else:
            if not editing_prompt.strip():
                st.error("Please describe the changes you want to make")
            if not image_urls:
                st.error("Please provide at least one image")


def _show_image_editing_sidebar():
    """Show sidebar content for image editing."""
    st.markdown("""
    ### 🎨 PixONscript Image Tools
    
    **Create Images (Flux):**
    - Generate new images from text descriptions
    - Professional product shots
    - Marketing-ready visuals
    - Multiple variations
    
    **Edit Images (Nano Banana):**
    - Enhance image quality
    - Apply style transformations
    - Improve lighting and colors
    - Brand-appropriate styling
    
    **For Veo3 Integration:**
    - All edited/created images are optimized for Veo3
    - Seamless integration with video workflow
    - Maintain aspect ratios and quality
    """)
    
    with st.expander("💡 Tips for Better Results"):
        st.markdown("""
        **For Image Creation:**
        - Be specific about style, lighting, and composition
        - Mention "professional", "advertising", "product shot" for commercial use
        - Include details about background and setting
        
        **For Image Editing:**
        - Describe specific changes you want
        - Use editing intents that match your goal
        - Upload high-quality source images
        """)


def _show_common_video_settings():
    """Show common video settings for both types."""
    col1a, col1b = st.columns(2)
    with col1a:
        # Veo3 only supports 8 seconds duration through FAL.ai
        duration = 8
        st.metric(
            "Video Duration",
            "8 seconds",
            help="Veo 3 through FAL.ai only supports 8-second videos"
        )
    
    with col1b:
        aspect_ratio = st.selectbox(
            "Aspect Ratio:",
            ["16:9", "9:16", "1:1"],
            help="Choose the video format - validated against FAL.ai Veo3 API"
        )
        st.session_state.aspect_ratio = aspect_ratio
    
    # Enhanced video quality options
    st.markdown("### 🎥 Video Quality Settings")
    col2a, col2b = st.columns(2)
    
    with col2a:
        resolution = st.selectbox(
            "Resolution:",
            ["720p", "1080p"],
            index=0,
            help="Higher resolution uses more credits (1080p costs ~50% more)"
        )
        st.session_state.resolution = resolution
    
    with col2b:
        generate_audio = st.checkbox(
            "Generate Audio",
            value=True,
            help="Uncheck to save 33% credits (audio-free video)"
        )
        st.session_state.generate_audio = generate_audio
    
    # Speed/Quality trade-off section
    st.markdown("### ⚡ Speed & Cost Options")
    
    # Fast mode selection with detailed info
    use_fast_mode = st.radio(
        "Generation Mode:",
        ["Standard Quality", "Fast Mode (Budget-Friendly)"],
        index=0,
        help="Choose between standard quality or faster, more cost-effective generation"
    )
    
    st.session_state.use_fast_mode = (use_fast_mode == "Fast Mode (Budget-Friendly)")
    
    # Show detailed comparison
    if st.session_state.use_fast_mode:
        st.success("💰 **Fast Mode Selected** - 60-80% cost savings!")
        with st.expander("📊 Fast Mode Details"):
            st.markdown("""
            **Cost Savings:**
            - Text-to-Video: $0.25/sec (no audio), $0.40/sec (with audio)
            - Image-to-Video: $0.27/sec (no audio), $0.40/sec (with audio)
            - **60-80% cheaper** than standard mode
            
            **Quality:**
            - Slightly faster inference
            - Good quality for most use cases
            - May have minor quality differences in complex scenes
            
            **Best For:**
            - Quick prototyping
            - Budget-conscious projects
            - Social media content
            - Testing and experimentation
            """)
    else:
        st.info("🎨 **Standard Mode** - Highest quality results")
        with st.expander("📊 Standard Mode Details"):
            st.markdown("""
            **Quality:**
            - Maximum quality and detail
            - Best for professional use
            - Optimal handling of complex scenes
            
            **Cost:**
            - Premium pricing for best results
            - Ideal for final production content
            
            **Best For:**
            - Professional projects
            - Marketing campaigns
            - High-quality presentations
            - Final production videos
            """)
    
    # Cost estimation summary
    mode_text = "Fast" if st.session_state.use_fast_mode else "Standard"
    audio_text = "with audio" if generate_audio else "no audio"
    st.info(f"💰 **Current Selection:** {mode_text} mode, {resolution}, {audio_text}")


def _show_image_to_video_settings():
    """Show settings specific to image-to-video."""
    st.markdown("### 🎥 Video Settings")
    col2a, col2b = st.columns(2)
    
    with col2a:
        st.metric(
            "Duration",
            "8 seconds",
            help="Veo 3 image-to-video only supports 8-second videos"
        )
    
    with col2b:
        generate_audio = st.checkbox(
            "Generate Audio",
            value=True,
            help="Uncheck to save 33% credits (audio-free video)"
        )
        st.session_state.generate_audio = generate_audio
    
    # Speed/Quality trade-off section for image-to-video
    st.markdown("### ⚡ Speed & Cost Options")
    
    # Fast mode selection with detailed info
    use_fast_mode = st.radio(
        "Generation Mode:",
        ["Standard Quality", "Fast Mode (Budget-Friendly)"],
        index=0,
        help="Choose between standard quality or faster, more cost-effective generation",
        key="image_to_video_mode"
    )
    
    st.session_state.use_fast_mode = (use_fast_mode == "Fast Mode (Budget-Friendly)")
    
    # Show detailed comparison for image-to-video
    if st.session_state.use_fast_mode:
        st.success("💰 **Fast Mode Selected** - Significant cost savings!")
        with st.expander("📊 Image-to-Video Fast Mode Details"):
            st.markdown("""
            **Cost Savings:**
            - $0.27/sec (no audio), $0.40/sec (with audio)
            - Example: 8-second video with audio = $3.20 (vs ~$8-12 standard)
            
            **Quality:**
            - Good animation quality for most use cases
            - Faster processing time
            - Maintains image fidelity
            
            **Best For:**
            - Social media animations
            - Quick previews
            - Budget projects
            - Testing concepts
            """)
    else:
        st.info("🎨 **Standard Mode** - Premium animation quality")
        with st.expander("📊 Standard Mode Details"):
            st.markdown("""
            **Quality:**
            - Highest animation quality
            - Best motion consistency
            - Superior detail preservation
            
            **Best For:**
            - Professional animations
            - Marketing content
            - High-end presentations
            """)
    
    # Advanced options
    with st.expander("🔧 Advanced Options"):
        enhance_prompt = st.checkbox(
            "Auto-enhance animation prompt",
            value=False,
            help="Use AI to enhance your animation description for better results"
        )
        st.session_state.enhance_prompt = enhance_prompt
    
    # Cost estimation summary
    mode_text = "Fast" if st.session_state.use_fast_mode else "Standard"
    audio_text = "with audio" if generate_audio else "no audio"
    st.info(f"💰 **Current Selection:** {mode_text} mode, {audio_text}")


def _show_advanced_options():
    """Show advanced options for text-to-video."""
    with st.expander("🔧 Advanced Options"):
        enhance_prompt = st.checkbox(
            "Auto-enhance prompts",
            value=False,
            help="Let FAL.ai automatically enhance your prompts for better results"
        )
        st.session_state.enhance_prompt = enhance_prompt
        
        col3a, col3b = st.columns(2)
        with col3a:
            use_negative_prompt = st.checkbox("Use negative prompt", value=False)
            negative_prompt = ""
            if use_negative_prompt:
                negative_prompt = st.text_area(
                    "Negative prompt:",
                    placeholder="What to avoid in the video (e.g., blurry, low quality, distorted)",
                    height=80
                )
            st.session_state.negative_prompt = negative_prompt
        
        with col3b:
            use_seed = st.checkbox("Use seed for reproducibility", value=False)
            seed = None
            if use_seed:
                seed = st.number_input(
                    "Seed:",
                    min_value=0,
                    max_value=2147483647,
                    value=42,
                    help="Same seed produces similar results"
                )
            st.session_state.seed = seed


def _show_research_options():
    """Show research options for text-to-video."""
    st.markdown("### 🔍 Research Options")
    enable_web_search = st.checkbox(
        "Enable web search for additional context",
        value=True,
        help="Search for product information to enhance the prompt"
    )
    
    st.markdown("### ⚙️ Prompt Generation")
    prompt_format = st.radio(
        "Choose prompt generation method:",
        ["JSON (Recommended)", "YAML (Legacy)"],
        index=0,
        help="JSON format produces better video results with structured prompts optimized for Veo 3"
    )
    
    # Optional brand name for JSON prompts
    brand_name = None
    if prompt_format == "JSON (Recommended)":
        brand_name = st.text_input(
            "Brand name (optional):",
            placeholder="Example: Apple, Nike, Tesla",
            help="Brand name helps apply appropriate visual styles and presentation"
        )
    
    # File upload for additional context
    uploaded_files = st.file_uploader(
        "Upload reference materials (optional):",
        accept_multiple_files=True,
        type=['png', 'jpg', 'jpeg', 'pdf', 'txt'],
        help="Upload images or documents for additional context"
    )
    
    # Store values in session state
    st.session_state.enable_web_search = enable_web_search
    st.session_state.prompt_format = prompt_format
    st.session_state.brand_name = brand_name
    st.session_state.uploaded_files = uploaded_files


def _show_text_to_video_sidebar():
    """Show sidebar content for text-to-video."""
    st.markdown("### 💡 Tips for Better Results")
    st.info("""
    **Good descriptions include:**
    - Specific product or subject
    - Desired actions or movements
    - Environment/setting details
    - Visual style preferences
    
    **Examples:**
    - "Unboxing luxury watch with elegant presentation"
    - "Coffee brewing process with steam and close-ups"
    - "Smartphone camera features demonstration"
    """)
    
    st.markdown("### ⏱️ Duration Guidelines")
    st.warning("""
    **8-second limit means:**
    - Focus on 1-2 key moments
    - Quick, impactful visuals
    - Concise storytelling
    - Smooth transitions
    """)
    
    st.markdown("### 🚀 Mode Selection")
    st.success("""
    **Fast Mode:** 60-80% cost savings
    **Standard:** Highest quality
    
    Fast mode is great for prototyping, social media, and budget projects!
    """)


def _show_image_to_video_sidebar():
    """Show sidebar content for image-to-video."""
    st.markdown("### � Seamless Integration")
    st.success("""
    **🎨 Use Your Created Images:**
    - Select from your Image Library
    - Auto-filled descriptions
    - Optimized for Veo3 animation
    - No re-upload needed!
    """)
    
    st.markdown("### �💡 Animation Tips")
    st.info("""
    **Good animations include:**
    - Natural movements (breathing, blinking)
    - Object interactions
    - Camera movements (zoom, pan)
    - Environmental effects (wind, lighting)
    
    **Examples:**
    - "Person looks up and smiles at camera"
    - "Product rotates to show all angles"
    - "Gentle breeze moves hair and clothing"
    """)
    
    st.markdown("### 🖼️ Image Guidelines")
    st.success("""
    **Best results with:**
    - 16:9 aspect ratio images
    - 720p+ resolution
    - Clear, well-lit subjects
    - Minimal motion blur
    """)
    
    st.markdown("### ⚡ Animation Types")
    st.info("""
    - **Subtle:** Breathing, micro-expressions
    - **Dynamic:** Walking, gesturing
    - **Environmental:** Wind, lighting effects  
    - **Camera:** Zoom, pan, rotation
    - **Transform:** Object changes, morphing
    """)
    
    st.markdown("### 🚀 Mode Selection")
    st.success("""
    **Fast Mode:** Major cost savings (~$3.20 for 8s with audio)
    **Standard:** Premium animation quality
    
    Fast mode delivers good results for most use cases!
    """)


def step_submit_image_video():
    """Step for submitting image-to-video generation."""
    st.title("🎬 Generate Image-to-Video")
    
    inputs = st.session_state.user_inputs
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 🖼️ Image Animation Request")
        
        # Show image
        if inputs.get("image_url"):
            try:
                st.image(inputs["image_url"], caption="Input Image", use_container_width=True)
            except Exception as e:
                st.error(f"Could not display image: {e}")
        
        # Show animation details
        st.markdown("**Animation Description:**")
        st.write(inputs["animation_prompt"])
        
        if inputs.get("image_description"):
            st.markdown("**Image Content:**")
            st.write(inputs["image_description"])
        
        if inputs.get("style_preferences"):
            st.markdown("**Style Preferences:**")
            st.write(inputs["style_preferences"])
        
        st.markdown("### ⚙️ Generation Settings")
        col1a, col1b = st.columns(2)
        
        with col1a:
            st.write(f"**Duration:** 8 seconds")
            st.write(f"**Audio:** {'Enabled' if inputs['generate_audio'] else 'Disabled'}")
        
        with col1b:
            st.write(f"**Prompt Enhancement:** {'Enabled' if inputs['enhance_prompt'] else 'Disabled'}")
        
        # Cost estimation
        base_cost = "Fast mode" if inputs.get("use_fast_mode", False) else "Standard mode"
        if inputs.get("use_fast_mode", False):
            if inputs["generate_audio"]:
                estimated_cost = "Fast: $3.20 for 8s (60-80% savings)"
            else:
                estimated_cost = "Fast: $2.16 for 8s (60-80% savings)"
        else:
            estimated_cost = "Standard rate"
            if not inputs["generate_audio"]:
                estimated_cost += " (33% savings - no audio)"
        
        st.markdown(f"**Estimated Cost:** {estimated_cost}")
        
        # Check API key
        fal_key = os.getenv("FAL_KEY", "")
        if not fal_key:
            st.error("❌ FAL_KEY not found in environment. Video generation requires a valid API key.")
            return
        
        st.success("✅ Ready for image-to-video generation")
    
    with col2:
        st.markdown("### ℹ️ What happens next")
        st.info("""
        1. **Prompt Enhancement:** AI optimizes your animation description
        2. **Image Processing:** Your image is prepared for animation
        3. **Video Generation:** Veo3 creates the animated video
        4. **Download:** Video will be ready in 2-5 minutes
        """)
        
        st.markdown("### 🎬 Image-to-Video Features")
        st.success("""
        ✅ Natural motion from static images
        ✅ Maintains image quality
        ✅ 8-second smooth animations
        ✅ Audio generation optional
        """)
    
    # Action buttons
    st.divider()
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col1:
        if st.button("← Back to Input", key="submit_image_back", use_container_width=True):
            st.session_state.current_step = "input"
            st.rerun()
    
    with col2:
        if st.button("🎬 Generate Animated Video", key="submit_image_generate", type="primary", use_container_width=True):
            try:
                # Use enhanced prompt if available, otherwise fallback to original
                final_prompt = st.session_state.get("final_image_prompt", inputs["animation_prompt"])
                
                # Show loading state immediately
                loading_placeholder = st.empty()
                progress_placeholder = st.empty()
                status_placeholder = st.empty()
                
                with loading_placeholder.container():
                    st.info("🚀 **Submitting to FAL.ai Veo3...**")
                    
                with progress_placeholder.container():
                    progress_bar = st.progress(0)
                    
                with status_placeholder.container():
                    status_text = st.empty()
                    status_text.text("📤 Preparing image-to-video request...")
                
                # Step 1: Show preparation
                import time
                progress_bar.progress(20)
                status_text.text("🖼️ Validating image URL...")
                time.sleep(0.5)
                
                # Step 2: Show API submission
                progress_bar.progress(40)
                status_text.text("🎬 Submitting to FAL.ai Veo3 API...")
                time.sleep(0.3)
                
                # Step 3: Actual API call with loading indication
                progress_bar.progress(60)
                status_text.text("⏳ Sending request to Veo3 servers...")
                
                # Submit image-to-video generation
                result = st.session_state.agent.generate_image_to_video(
                    prompt=final_prompt,
                    image_url=inputs["image_url"],
                    duration="8s",
                    generate_audio=inputs["generate_audio"],
                    enhance_prompt=False,  # Already enhanced in previous step
                    image_description=inputs.get("image_description"),
                    style_preferences=inputs.get("style_preferences"),
                    use_fast_mode=inputs.get("use_fast_mode", False)
                )
                
                # Step 4: Process response
                progress_bar.progress(80)
                status_text.text("📋 Processing FAL.ai response...")
                time.sleep(0.3)
                
                if result["success"]:
                    st.session_state.video_request_id = result["request_id"]
                    st.session_state.generation_status = result
                    
                    # Step 5: Success feedback
                    progress_bar.progress(100)
                    status_text.text("✅ Successfully submitted to FAL.ai!")
                    
                    # Clear loading indicators
                    time.sleep(1)
                    loading_placeholder.empty()
                    progress_placeholder.empty()
                    status_placeholder.empty()
                    
                    # Show success message with details
                    st.success(f"✅ **Video generation started successfully!**")
                    st.info(f"📋 **Request ID:** `{result['request_id']}`")
                    
                    # Show request details
                    with st.expander("📊 Request Details", expanded=True):
                        col1a, col1b = st.columns(2)
                        with col1a:
                            st.write(f"**Status:** {result.get('status', 'submitted')}")
                            st.write(f"**Duration:** {result.get('duration', '8s')}")
                            mode_text = "Fast Mode" if inputs.get('use_fast_mode', False) else "Standard Mode"
                            st.write(f"**Generation Mode:** {mode_text}")
                        with col1b:
                            st.write(f"**Audio:** {'Enabled' if result.get('generate_audio', True) else 'Disabled'}")
                            st.write(f"**Enhanced:** {'Yes' if result.get('prompt_enhanced', False) else 'No'}")
                    
                    # Auto-redirect after showing success
                    st.info("🔄 **Redirecting to dashboard in 3 seconds...**")
                    time.sleep(3)
                    
                    # Force transition to status page
                    st.session_state.current_step = "status"
                    st.rerun()
                    
                else:
                    # Clear loading indicators on error
                    loading_placeholder.empty()
                    progress_placeholder.empty()
                    status_placeholder.empty()
                    
                    st.error(f"❌ **Generation failed:** {result['error']}")
                    st.error("Please check your image URL and try again.")
                    
            except Exception as e:
                # Clear any loading indicators on exception
                try:
                    loading_placeholder.empty()
                    progress_placeholder.empty() 
                    status_placeholder.empty()
                except:
                    pass
                    
                st.error(f"❌ **Error submitting generation:** {str(e)}")
                st.error("Please try again or contact support if the issue persists.")
    
    with col3:
        if st.button("📊 Dashboard", key="submit_image_dashboard", use_container_width=True):
            st.session_state.current_step = "status"
            st.rerun()


def step_generate_image_prompt():
    """Step for generating enhanced JSON prompts for image-to-video."""
    st.title("🎬 Enhancing Your Animation Prompt")
    
    inputs = st.session_state.user_inputs
    
    # Show inputs summary
    with st.expander("📋 Your Inputs", expanded=False):
        st.write("**Image URL:**", inputs["image_url"])
        if inputs.get("image_description"):
            st.write("**Image Content:**", inputs["image_description"])
        st.write("**Animation Description:**", inputs["animation_prompt"])
        if inputs["style_preferences"]:
            st.write("**Style:**", inputs["style_preferences"])
        st.write("**Duration:**", f"{inputs['duration']} seconds")
        st.write("**Audio:**", "Enabled" if inputs["generate_audio"] else "Disabled")
        st.write("**Enhancement:**", "Enabled" if inputs["enhance_prompt"] else "Disabled")
    
    # Generate enhanced prompt
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Initialize agent session
        if not st.session_state.agent.current_session.get("session_id"):
            st.session_state.agent.start_new_session()
        
        progress_bar.progress(20)
        status_text.text("🧠 Analyzing image content...")
        
        progress_bar.progress(50)
        status_text.text("🎬 Generating enhanced animation prompt...")
        
        # Generate JSON prompt specifically for image-to-video
        result = st.session_state.agent.generate_image_to_video_json_prompt(
            animation_prompt=inputs["animation_prompt"],
            image_url=inputs["image_url"],
            image_description=inputs.get("image_description"),
            style_preferences=inputs.get("style_preferences"),
            enhance_prompt=inputs["enhance_prompt"]
        )
        
        progress_bar.progress(100)
        
        if result["success"]:
            status_text.text("✅ Enhanced prompt generated successfully!")
            st.session_state.generated_image_prompt = result["enhanced_prompt"]
            st.session_state.image_prompt_data = result
            
            time.sleep(1)  # Brief pause to show success
            st.session_state.current_step = "review_image_prompt"
            st.rerun()
        else:
            st.error(f"❌ Enhancement failed: {result['error']}")
            if st.button("← Back to Input", key="generate_image_back_error"):
                st.session_state.current_step = "input"
                st.rerun()
    
    except Exception as e:
        st.error(f"❌ An error occurred: {e}")
        if st.button("← Back to Input", key="generate_image_back_exception"):
            st.session_state.current_step = "input"
            st.rerun()


def step_process_image_editing():
    """Step for processing image editing and creation requests."""
    st.title("🎨 Processing Image Request")
    
    inputs = st.session_state.user_inputs
    operation = inputs.get("operation", "create")
    
    if operation == "create":
        st.markdown(f"### 🆕 Creating new image(s)")
        st.write(f"**Prompt:** {inputs['prompt']}")
        st.write(f"**Number of images:** {inputs['num_images']}")
    else:
        st.markdown(f"### ✏️ Editing image(s)")
        st.write(f"**Editing prompt:** {inputs['prompt']}")
        st.write(f"**Number of input images:** {len(inputs['image_urls'])}")
        st.write(f"**Editing intent:** {inputs['editing_intent']}")
        st.write(f"**Variations per image:** {inputs['num_images']}")
    
    # Progress indicator
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Initialize agent if not already done
        if not hasattr(st.session_state, 'agent') or st.session_state.agent is None:
            if not initialize_agent():
                st.error("Failed to initialize agent")
                return
        
        status_text.text("🔄 Processing your request...")
        progress_bar.progress(25)
        
        # Execute the appropriate operation
        if operation == "create":
            result = st.session_state.agent.create_image(
                prompt=inputs["prompt"],
                num_images=inputs["num_images"],
                output_format=inputs.get("output_format", "jpeg"),
                prepare_for_veo3=inputs.get("prepare_for_veo3", True)
            )
        else:
            result = st.session_state.agent.edit_image(
                prompt=inputs["prompt"],
                image_urls=inputs["image_urls"],
                editing_intent=inputs.get("editing_intent", "enhance"),
                num_images=inputs["num_images"],
                output_format=inputs.get("output_format", "jpeg"),
                prepare_for_veo3=inputs.get("prepare_for_veo3", True)
            )
        
        progress_bar.progress(75)
        status_text.text("✅ Processing complete!")
        
        if result["success"]:
            # Store result in session state
            st.session_state.image_editing_result = result
            
            progress_bar.progress(100)
            
            # Display results
            st.success(f"✅ {operation.title()} completed successfully!")
            st.write(f"**Request ID:** {result['request_id']}")
            st.write(f"**Generated images:** {result['num_images']}")
            
            if result.get("enhanced_prompt"):
                st.write(f"**Enhanced prompt:** {result['enhanced_prompt']}")
            
            # Show generated/edited images
            st.markdown("### 🖼️ Results")
            
            cols = st.columns(min(len(result["images"]), 3))
            for i, image in enumerate(result["images"]):
                with cols[i % 3]:
                    try:
                        st.image(image["url"], caption=f"Image {i+1}", use_container_width=True)
                        
                        # Download button for each image
                        if st.button(f"📥 Download Image {i+1}", key=f"download_img_{i}"):
                            try:
                                import requests
                                response = requests.get(image["url"])
                                if response.status_code == 200:
                                    st.download_button(
                                        label=f"💾 Save Image {i+1}",
                                        data=response.content,
                                        file_name=f"generated_image_{i+1}.{inputs.get('output_format', 'jpeg')}",
                                        mime=f"image/{inputs.get('output_format', 'jpeg')}",
                                        key=f"save_img_{i}"
                                    )
                                else:
                                    st.error(f"Failed to download image {i+1}")
                            except Exception as e:
                                st.error(f"Download failed: {e}")
                    except Exception as e:
                        st.error(f"Could not display image {i+1}: {e}")
                        st.write(f"Image URL: {image['url']}")
            
            # Show Veo3 preparation if enabled
            if result.get("veo3_ready") and inputs.get("prepare_for_veo3"):
                st.markdown("### 🎬 Ready for Video Generation")
                st.success("✅ Images are optimized and ready for Veo3 video generation!")
                
                with st.expander("📋 Veo3 Integration Details"):
                    for i, veo3_data in enumerate(result["veo3_ready"]):
                        st.write(f"**Image {i+1} Veo3 Data:**")
                        st.json(veo3_data)
            
            # Action buttons
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("← Back to Input", key="editing_back", use_container_width=True):
                    st.session_state.current_step = "input"
                    st.rerun()
            
            with col2:
                if st.button("🔄 Edit Again", key="editing_again", use_container_width=True):
                    # Keep the same operation type but reset to input
                    st.session_state.current_step = "input"
                    st.rerun()
            
            with col3:
                if inputs.get("prepare_for_veo3") and result.get("veo3_ready"):
                    if st.button("🎬 Use for Video", key="use_for_video", type="primary", use_container_width=True):
                        # Prepare the first image for video generation
                        first_image = result["images"][0]
                        st.session_state.user_inputs = {
                            "video_type": "image-to-video",
                            "image_url": first_image["url"],
                            "image_description": f"Image created/edited with: {result['enhanced_prompt']}",
                            "animation_prompt": "Add natural, professional movement and animation suitable for advertising",
                            "style_preferences": "professional, smooth, marketing-ready",
                            "duration": 8,
                            "generate_audio": True,
                            "enhance_prompt": True,
                            "use_fast_mode": False
                        }
                        st.session_state.current_step = "generate_image_prompt"
                        st.rerun()
        
        else:
            progress_bar.progress(100)
            st.error(f"❌ {operation.title()} failed: {result.get('error', 'Unknown error')}")
            
            # Error recovery options
            st.markdown("### 🔧 What to try:")
            st.markdown("""
            - Check your prompt for clarity and specificity
            - Ensure image URLs are accessible (for editing)
            - Try a different editing intent
            - Reduce the number of images requested
            """)
            
            if st.button("← Back to Input", key="editing_error_back"):
                st.session_state.current_step = "input"
                st.rerun()
    
    except Exception as e:
        progress_bar.progress(100)
        st.error(f"❌ An error occurred: {str(e)}")
        
        if st.button("← Back to Input", key="editing_exception_back"):
            st.session_state.current_step = "input"
            st.rerun()


def step_review_image_prompt():
    """Step for reviewing and editing the enhanced image-to-video prompt."""
    st.title("📝 Review Your Enhanced Animation Prompt")
    
    inputs = st.session_state.user_inputs
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Create tabs for different views
        tab1, tab2, tab3 = st.tabs(["🎯 Final Prompt", "📊 JSON Structure", "🔧 Details"])
        
        with tab1:
            st.markdown("### 🎬 Enhanced Animation Prompt")
            
            # Show the enhanced prompt for editing
            enhanced_prompt = st.text_area(
                "Enhanced animation description:",
                value=st.session_state.generated_image_prompt,
                height=200,
                help="Review and edit the AI-enhanced animation prompt that will be sent to FAL.ai"
            )
            
            # Show original for comparison
            with st.expander("📋 Original vs Enhanced Comparison"):
                col1a, col1b = st.columns(2)
                with col1a:
                    st.markdown("**Original:**")
                    st.write(inputs["animation_prompt"])
                with col1b:
                    st.markdown("**Enhanced:**")
                    st.write(st.session_state.generated_image_prompt)
        
        with tab2:
            st.markdown("### 📊 JSON Structure")
            # Show the JSON structure if available
            if st.session_state.image_prompt_data and "json_prompt" in st.session_state.image_prompt_data:
                json_prompt = st.session_state.image_prompt_data["json_prompt"]
                if hasattr(json_prompt, 'model_dump'):
                    st.json(json_prompt.model_dump())
                elif hasattr(json_prompt, 'dict'):
                    st.json(json_prompt.dict())
                else:
                    st.json(json_prompt)
            else:
                st.info("JSON structure will be shown here after prompt generation")
            
            # Show the raw JSON string that will be sent to FAL.ai
            if st.session_state.generated_image_prompt:
                st.markdown("### 📤 Raw JSON String (sent to FAL.ai)")
                st.code(st.session_state.generated_image_prompt, language="json")
        
        with tab3:
            st.markdown("### � Technical Details")
            # Show image for reference
            if inputs.get("image_url"):
                try:
                    st.image(inputs["image_url"], caption="Animation Source Image", use_container_width=True)
                except Exception as e:
                    st.error(f"Could not display image: {e}")
            
            st.write("**Image URL:**", inputs["image_url"])
            if inputs.get("image_description"):
                st.write("**Image Content:**", inputs["image_description"])
            st.write("**Duration:**", f"{inputs['duration']} seconds")
            st.write("**Audio:**", "Enabled" if inputs["generate_audio"] else "Disabled")
            st.write("**Enhancement:**", "Enabled" if inputs["enhance_prompt"] else "Disabled")
        
        # Warning about token usage
        st.markdown("---")
        st.warning("⚠️ **Token Usage Warning**: The next step will use FAL.ai tokens to generate your video!")
        
        # Action buttons
        col1a, col1b, col1c = st.columns(3)
        
        with col1a:
            if st.button("← Back to Input", key="review_image_back", use_container_width=True):
                st.session_state.current_step = "input"
                st.rerun()
        
        with col1b:
            if st.button("🔄 Regenerate Prompt", key="review_image_regenerate", use_container_width=True):
                st.session_state.current_step = "generate_image_prompt"
                st.rerun()
        
        with col1c:
            if st.button("🎬 Generate Video (Spend Tokens)", key="review_image_generate_video", type="primary", use_container_width=True):
                st.session_state.final_image_prompt = enhanced_prompt
                st.session_state.current_step = "submit_image_video"
                st.rerun()
    
    with col2:
        # Show enhancement summary
        if st.session_state.image_prompt_data:
            result = st.session_state.image_prompt_data
            
            st.markdown("### 📊 Enhancement Summary")
            
            if "animation_type" in result:
                st.write(f"**Animation Type:** {result['animation_type']}")
            
            if "motion_elements" in result:
                st.markdown("**Motion Elements:**")
                for element in result["motion_elements"]:
                    st.write(f"- {element}")
            
            if "enhancement_applied" in result:
                st.write(f"**Enhancement:** {'Applied' if result['enhancement_applied'] else 'Skipped'}")
        
        # Tips
        st.markdown("### 💡 Animation Tips")
        st.info("""
        **Good animations include:**
        - Natural, believable motion
        - Smooth transitions
        - Consistent lighting
        - Realistic physics
        
        **For 8 seconds:**
        - Focus on 1-2 key movements
        - Subtle but noticeable changes
        - Maintain image quality
        """)


def step_generate_prompt():
    """Step 2: Generate the prompt (JSON or YAML based on user choice)."""
    st.title("⚙️ Generating Your Video Prompt")
    
    inputs = st.session_state.user_inputs
    prompt_format = inputs.get("prompt_format", "JSON (Recommended)")
    
    # Show inputs summary
    with st.expander("📋 Your Inputs", expanded=False):
        st.write("**Description:**", inputs["description"])
        if inputs["style_preferences"]:
            st.write("**Style:**", inputs["style_preferences"])
        if inputs.get("brand_name"):
            st.write("**Brand:**", inputs["brand_name"])
        st.write("**Duration:**", f"{inputs['duration']} seconds")
        st.write("**Aspect Ratio:**", inputs["aspect_ratio"])
        st.write("**Web Search:**", "Enabled" if inputs["enable_web_search"] else "Disabled")
        st.write("**Prompt Format:**", prompt_format)
    
    # Generate prompt
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Initialize agent session
        if not st.session_state.agent.current_session.get("session_id"):
            st.session_state.agent.start_new_session()
        
        progress_bar.progress(20)
        status_text.text("🔍 Gathering data...")
        
        # Determine data sources
        data_sources = ["web"] if inputs["enable_web_search"] else []
        if inputs["uploaded_files"]:
            data_sources.append("upload")
        
        progress_bar.progress(50)
        status_text.text("🧠 Generating prompt...")
        
        # Generate the prompt based on format choice
        if prompt_format == "JSON (Recommended)":
            result = st.session_state.agent.generate_json_prompt(
                description=inputs["description"],
                style_preferences=inputs["style_preferences"],
                duration_seconds=inputs["duration"],
                data_sources=data_sources,
                brand_name=inputs.get("brand_name")
            )
            prompt_key = "json_prompt"
        else:  # YAML format
            result = st.session_state.agent.generate_prompt(
                description=inputs["description"],
                style_preferences=inputs["style_preferences"],
                duration_seconds=inputs["duration"],
                data_sources=data_sources
            )
            prompt_key = "yaml_prompt"
        
        progress_bar.progress(100)
        
        if result["success"]:
            status_text.text("✅ Prompt generated successfully!")
            st.session_state.generated_prompt = result[prompt_key]
            st.session_state.prompt_format = prompt_format
            st.session_state.generation_result = result
            
            time.sleep(1)  # Brief pause to show success
            st.session_state.current_step = "review"
            st.rerun()
        else:
            st.error(f"❌ Generation failed: {result['error']}")
            if st.button("← Back to Input", key="text_gen_back_error"):
                st.session_state.current_step = "input"
                st.rerun()
    
    except Exception as e:
        st.error(f"❌ An error occurred: {e}")
        if st.button("← Back to Input", key="text_gen_back_exception"):
            st.session_state.current_step = "input"
            st.rerun()


def step_review_edit():
    """Step 3: Review and edit the generated prompt (JSON or YAML)."""
    st.title("📋 Review & Edit Your Video Prompt")
    
    prompt_format = getattr(st.session_state, 'prompt_format', 'JSON (Recommended)')
    is_json = prompt_format == "JSON (Recommended)"
    
    st.markdown(f"### Generated {prompt_format.split()[0]} Prompt")
    st.info(f"✨ Review the generated {prompt_format.split()[0].lower()} prompt below. You can edit it directly before generating your video.")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Prompt editor
        if is_json:
            edited_prompt = st.text_area(
                "JSON Prompt (editable):",
                value=st.session_state.generated_prompt,
                height=400,
                help="Edit the JSON directly. Make sure to maintain proper JSON syntax."
            )
        else:
            edited_prompt = st.text_area(
                "YAML Prompt (editable):",
                value=st.session_state.generated_prompt,
                height=400,
                help="Edit the YAML directly. Make sure to maintain proper YAML syntax."
            )
        
        # Validation
        is_valid = False
        try:
            if is_json:
                import json
                parsed_json = json.loads(edited_prompt)
                # Basic validation for JSON structure - check for description field (our main field)
                if "description" in parsed_json:
                    st.success("✅ JSON is valid and contains required description field")
                    is_valid = True
                else:
                    st.warning("⚠️ JSON missing required 'description' field")
            else:
                yaml_schema = YAMLPromptSchema.from_yaml(edited_prompt)
                if yaml_schema.validate_timeline_sequence():
                    st.success("✅ YAML is valid and timeline sequence is correct")
                    is_valid = True
                else:
                    st.warning("⚠️ Timeline sequence validation failed")
        except Exception as e:
            st.error(f"❌ {prompt_format.split()[0]} validation error: {e}")
        
        # Action buttons
        col1a, col1b, col1c = st.columns(3)
        
        with col1a:
            if st.button("← Back to Input", key="review_text_back", use_container_width=True):
                st.session_state.current_step = "input"
                st.rerun()
        
        with col1b:
            if st.button("🔄 Regenerate", key="review_text_regenerate", use_container_width=True):
                st.session_state.current_step = "generate"
                st.rerun()
        
        with col1c:
            if st.button("✅ Approve & Generate Video", type="primary", use_container_width=True, disabled=not is_valid, key="text_approve_generate"):
                if is_valid:
                    st.session_state.final_prompt = edited_prompt
                    st.session_state.current_step = "submit"
                    st.rerun()
    
    with col2:
        # Show generation summary
        if hasattr(st.session_state, 'generation_result'):
            result = st.session_state.generation_result
            
            st.markdown("### 📊 Generation Summary")
            
            if "gathered_data_summary" in result:
                data_summary = result["gathered_data_summary"]
                st.markdown("**Research Results:**")
                st.write(f"- Sources found: {data_summary['sources_count']}")
                st.write(f"- Key elements: {len(data_summary['key_elements'])}")
                st.write(f"- Assembly elements: {len(data_summary['assembled_elements'])}")
            
            # Show format-specific details
            if is_json and "prompt_data" in result:
                prompt_data = result["prompt_data"]
                st.markdown("**JSON Prompt Details:**")
                st.write(f"- Description: {prompt_data.get('description', 'N/A')[:50]}...")
                st.write(f"- Style: {prompt_data.get('style', 'N/A')[:50]}...")
                if "motion" in prompt_data:
                    motion = prompt_data['motion']
                    if isinstance(motion, dict):
                        st.write(f"- Motion: {motion.get('type', 'N/A')}")
                    else:
                        st.write(f"- Motion: {motion}")
                if "audio" in prompt_data:
                    audio = prompt_data['audio']
                    if isinstance(audio, dict):
                        st.write(f"- Audio: {audio.get('type', 'N/A')}")
                    else:
                        st.write(f"- Audio: {audio}")
                if "elements" in prompt_data:
                    st.write(f"- Elements: {len(prompt_data['elements'])} items")
            elif not is_json:
                if "metadata" in result:
                    metadata = result["metadata"]
                    st.markdown("**Metadata:**")
                    st.write(f"- Prompt name: {metadata['prompt_name']}")
                    st.write(f"- Style: {metadata['base_style'][:50]}...")
                
                if "timeline" in result:
                    timeline = result["timeline"]
                    st.markdown(f"**Timeline: {len(timeline)} steps**")
                    for i, step in enumerate(timeline[:3], 1):  # Show first 3 steps
                        st.write(f"{i}. {step['timestamp']}")
                    if len(timeline) > 3:
                        st.write(f"... and {len(timeline) - 3} more")
        
        # Tips
        st.markdown("### 💡 Editing Tips")
        st.info("""
        **Common edits:**
        - Adjust action descriptions
        - Modify audio descriptions
        - Change camera movements
        - Update visual elements
        - Refine timing
        
        **Maintain structure:**
        - Keep metadata fields
        - Preserve timeline format
        - Ensure proper timestamps
        """)


def step_submit_video():
    """Step 4: Submit video for generation."""
    st.title("🚀 Generate Your Video")
    
    st.markdown("### Final Video Configuration")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        # Get aspect ratio and duration from inputs
        inputs = st.session_state.user_inputs
        
        st.markdown("**Video Configuration:**")
        st.write(f"- **Duration:** 8 seconds (Veo 3 limit)")
        st.write(f"- **Aspect Ratio:** {inputs['aspect_ratio']}")
        st.write(f"- **Resolution:** {inputs['resolution']}")
        st.write(f"- **Audio:** {'Enabled' if inputs['generate_audio'] else 'Disabled'}")
        st.write(f"- **Prompt Enhancement:** {'Enabled' if inputs['enhance_prompt'] else 'Disabled'}")
        
        if inputs.get('negative_prompt'):
            st.write(f"- **Negative Prompt:** Enabled")
        if inputs.get('seed'):
            st.write(f"- **Seed:** {inputs['seed']}")
        
        # Cost estimation
        mode_cost = "60-80% cheaper" if inputs.get('use_fast_mode', False) else "Standard rate"
        resolution_cost = "~50% more" if inputs['resolution'] == "1080p" else "Standard"
        audio_cost = "33% less" if not inputs['generate_audio'] else "Standard"
        
        st.markdown("**Estimated Credit Usage:**")
        st.write(f"- **Generation mode:** {mode_cost}")
        if not inputs.get('use_fast_mode', False):  # Only show resolution cost for standard mode
            st.write(f"- **Resolution cost:** {resolution_cost}")
        st.write(f"- **Audio cost:** {audio_cost}")
        
        # Fast mode specific pricing
        if inputs.get('use_fast_mode', False):
            if inputs['generate_audio']:
                st.info("💰 **Fast Mode:** ~$3.20 for 8-second video with audio")
            else:
                st.info("💰 **Fast Mode:** ~$2.00 for 8-second video without audio")
        
        # Check API key
        fal_key = os.getenv("FAL_KEY", "")
        if not fal_key:
            st.error("❌ FAL_KEY not found in environment. Video generation requires a valid API key.")
            st.stop()
        
        st.success("✅ Ready for video generation")
    
    with col2:
        st.markdown("**Estimated Generation Time:**")
        st.info("⏱️ 2-5 minutes depending on complexity and queue")
        
        st.markdown("**What happens next:**")
        st.write("1. Prompt sent to Veo 3 API")
        st.write("2. Video generation begins")
        st.write("3. Status updates provided")
        st.write("4. Download link when ready")
    
    # Generate button
    st.divider()
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col1:
        if st.button("← Back to Review", use_container_width=True, key="config_back_review"):
            st.session_state.current_step = "review"
            st.rerun()
    
    with col2:
        if st.button("🎬 Generate Video Now", type="primary", use_container_width=True, key="config_generate_now"):
            try:
                # Show loading state immediately
                loading_placeholder = st.empty()
                progress_placeholder = st.empty()
                status_placeholder = st.empty()
                
                with loading_placeholder.container():
                    st.info("🚀 **Submitting to FAL.ai Veo3...**")
                    
                with progress_placeholder.container():
                    progress_bar = st.progress(0)
                    
                with status_placeholder.container():
                    status_text = st.empty()
                    status_text.text("📤 Preparing text-to-video request...")
                
                # Step 1: Show preparation
                progress_bar.progress(20)
                status_text.text("📝 Validating prompt and settings...")
                time.sleep(0.5)
                
                # Step 2: Show API submission
                progress_bar.progress(40)
                status_text.text("🎬 Submitting to FAL.ai Veo3 API...")
                time.sleep(0.3)
                
                # Step 3: Actual API call
                progress_bar.progress(60)
                status_text.text("⏳ Sending request to Veo3 servers...")
                
                # Submit video generation
                result = st.session_state.agent.generate_video(
                    prompt=st.session_state.final_prompt,
                    aspect_ratio=inputs["aspect_ratio"],
                    duration="8s",
                    resolution=inputs["resolution"],
                    enhance_prompt=inputs["enhance_prompt"],
                    generate_audio=inputs["generate_audio"],
                    negative_prompt=inputs.get("negative_prompt"),
                    seed=inputs.get("seed"),
                    use_fast_mode=inputs.get("use_fast_mode", False)
                )
                
                # Step 4: Process response
                progress_bar.progress(80)
                status_text.text("📋 Processing FAL.ai response...")
                time.sleep(0.3)
                
                if result["success"]:
                    st.session_state.video_request_id = result["request_id"]
                    st.session_state.generation_status = result
                    
                    # Step 5: Success feedback
                    progress_bar.progress(100)
                    status_text.text("✅ Successfully submitted to FAL.ai!")
                    
                    # Clear loading indicators
                    time.sleep(1)
                    loading_placeholder.empty()
                    progress_placeholder.empty()
                    status_placeholder.empty()
                    
                    # Show success message with details
                    st.success(f"✅ **Video generation started successfully!**")
                    st.info(f"📋 **Request ID:** `{result['request_id']}`")
                    
                    # Show request details
                    with st.expander("📊 Request Details", expanded=True):
                        col1a, col1b = st.columns(2)
                        with col1a:
                            st.write(f"**Aspect Ratio:** {inputs['aspect_ratio']}")
                            st.write(f"**Resolution:** {inputs['resolution']}")
                            mode_text = "Fast Mode" if inputs.get('use_fast_mode', False) else "Standard Mode"
                            st.write(f"**Generation Mode:** {mode_text}")
                        with col1b:
                            st.write(f"**Audio:** {'Enabled' if inputs['generate_audio'] else 'Disabled'}")
                            st.write(f"**Duration:** 8 seconds")
                    
                    # Auto-redirect after showing success
                    st.info("🔄 **Redirecting to dashboard in 3 seconds...**")
                    time.sleep(3)
                    
                    # Force transition to status page
                    st.session_state.current_step = "status"
                    st.rerun()
                else:
                    # Clear loading indicators on error
                    loading_placeholder.empty()
                    progress_placeholder.empty()
                    status_placeholder.empty()
                    
                    st.error(f"❌ **Failed to start generation:** {result['error']}")
            
            except Exception as e:
                # Clear any loading indicators on exception
                try:
                    loading_placeholder.empty()
                    progress_placeholder.empty() 
                    status_placeholder.empty()
                except:
                    pass
                    
                st.error(f"❌ **Error submitting video:** {e}")


def step_check_status():
    """Step 5: Enhanced status dashboard with analytics and queue management."""
    st.title("📊 PixONscript Creative Dashboard")
    
    try:
        # Initialize session data if needed
        if not hasattr(st.session_state, 'agent') or st.session_state.agent is None:
            st.error("❌ Agent not initialized. Please restart the application.")
            return
            
        # Check if we have a specific video request ID or show general dashboard
        if st.session_state.video_request_id:
            # Show specific video status
            show_specific_video_status()
        else:
            # Show general dashboard with all videos
            show_general_dashboard()
            
    except Exception as e:
        st.error(f"❌ Dashboard Error: {str(e)}")
        st.info("💡 Try refreshing the page or generating a new video")
        
        # Fallback: show basic library view
        try:
            st.divider()
            st.markdown("### 📚 Fallback Media Library")
            show_enhanced_media_library()
        except:
            st.warning("⚠️ Unable to load media library. Please restart the application.")


def show_specific_video_status():
    """Show status for a specific video request."""
    # Auto-refresh toggle
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.markdown(f"**Current Request:** `{st.session_state.video_request_id}`")
    with col2:
        auto_refresh = st.checkbox("🔄 Auto-refresh", value=False)
    with col3:
        if st.button("🔄 Refresh Now", key="status_refresh_now"):
            st.rerun()
    
    # Main dashboard
    tab1, tab2, tab3, tab4 = st.tabs(["🎬 Current Generation", "📈 Analytics", "🗂️ Queue Manager", "📚 Video Library"])
    
    with tab1:
        show_current_generation_status()
    
    with tab2:
        show_analytics_dashboard()
    
    with tab3:
        show_queue_manager()
    
    with tab4:
        show_enhanced_media_library()
    
    # Auto-refresh functionality
    if auto_refresh:
        time.sleep(5)
        st.rerun()


def show_general_dashboard():
    """Show general dashboard when no specific video is selected."""
    try:
        # Quick actions
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("� New Creation", type="primary", use_container_width=True, key="dashboard_new_creation"):
                st.session_state.current_step = "input"
                st.session_state.video_request_id = None
                st.rerun()
        
        with col2:
            if st.button("📚 View All Videos", use_container_width=True, key="dashboard_view_videos"):
                st.session_state.current_step = "status"
                # Force showing video library
                pass
        
        with col3:
            if st.button("🔄 Refresh Dashboard", use_container_width=True, key="dashboard_refresh"):
                # Reload agent data
                try:
                    st.session_state.agent.session_manager.load_all_sessions()
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Error refreshing: {e}")
        
        # Main tabs for general dashboard
        tab1, tab2, tab3 = st.tabs(["📚 Media Library", "📊 Analytics", "🗂️ Queue Manager"])
        
        with tab1:
            try:
                show_enhanced_media_library()
            except Exception as e:
                st.error(f"❌ Error loading media library: {e}")
                st.info("💡 Try refreshing the dashboard or generating new content")
        
        with tab2:
            try:
                show_analytics_dashboard()
            except Exception as e:
                st.error(f"❌ Error loading analytics: {e}")
                st.info("📊 Analytics will be available once you generate videos")
        
        with tab3:
            try:
                show_queue_manager()
            except Exception as e:
                st.error(f"❌ Error loading queue manager: {e}")
                st.info("🗂️ Queue manager will be available with active generations")
                
    except Exception as e:
        st.error(f"❌ General Dashboard Error: {str(e)}")
        st.info("💡 Try refreshing the page or restarting the application")


def show_current_generation_status():
    """Show detailed status for current video generation."""
    if not st.session_state.video_request_id:
        st.warning("⚠️ No specific video selected")
        st.info("Use the Video Library tab to view and manage your videos")
        return
        
    try:
        # Get current status - only if we have a valid request_id
        if not st.session_state.video_request_id:
            st.warning("⚠️ No video request ID found")
            return
            
        status_result = st.session_state.agent.check_video_status(st.session_state.video_request_id)
        
        # Status header with visual indicator
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            status_icons = {
                'processing': '🟡 Processing',
                'completed': '🟢 Completed',
                'failed': '🔴 Failed',
                'submitted': '🟡 Submitted',
                'queued': '🟠 Queued'
            }
            current_status = status_result.get('status', 'unknown')
            st.markdown(f"## {status_icons.get(current_status, '⚪ Unknown')}")
        
        with col2:
            if st.session_state.generation_status:
                gen_info = st.session_state.generation_status
                st.metric("Resolution", gen_info.get('resolution', 'Unknown'))
        
        with col3:
            if st.session_state.generation_status:
                gen_info = st.session_state.generation_status
                audio_status = "🔊 Enabled" if gen_info.get('generate_audio', True) else "🔇 Disabled"
                st.markdown(f"**Audio:** {audio_status}")
        
        # Detailed status information
        st.divider()
        
        if current_status == 'completed':
            st.success("🎉 Your video is ready!")
            
            if status_result.get('video_url'):
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    st.markdown("### 📥 Download Options")
                    st.markdown(f"[🎬 **Download Video**]({status_result['video_url']})")
                    
                    # Download to local storage
                    if st.button("💾 Save to Library", type="primary"):
                        try:
                            download_result = st.session_state.agent.download_video(st.session_state.video_request_id)
                            if download_result["success"]:
                                st.success(f"✅ Video saved to: {download_result['local_path']}")
                            else:
                                st.error(f"❌ Download failed: {download_result['error']}")
                        except Exception as e:
                            st.error(f"❌ Error downloading: {e}")
                
                with col2:
                    st.markdown("### 📊 Generation Details")
                    if st.session_state.generation_status:
                        gen_info = st.session_state.generation_status
                        st.write(f"**Request ID:** `{gen_info.get('request_id', 'N/A')}`")
                        st.write(f"**Aspect Ratio:** {gen_info.get('aspect_ratio', 'N/A')}")
                        st.write(f"**Resolution:** {gen_info.get('resolution', 'N/A')}")
                        st.write(f"**Enhancement:** {'Yes' if gen_info.get('enhance_prompt') else 'No'}")
                        
                        if 'estimated_cost' in gen_info:
                            cost_info = gen_info['estimated_cost']
                            st.write(f"**Credits Used:** ~{cost_info.get('estimated_credits', 'Unknown')}")
            
            # Action buttons
            st.divider()
            col1, col2, col3 = st.columns([1, 1, 1])
            with col1:
                if st.button("🆕 Generate Another", use_container_width=True):
                    st.session_state.current_step = "input"
                    st.session_state.video_request_id = None
                    st.rerun()
            with col2:
                if st.button("📝 Edit & Regenerate", use_container_width=True):
                    st.session_state.current_step = "review"
                    st.rerun()
            with col3:
                if st.button("📚 View Library", use_container_width=True):
                    st.session_state.show_video_library = True
                    st.rerun()
        
        elif current_status == 'processing':
            st.info("⏳ Your video is being generated. This typically takes 2-5 minutes.")
            
            # Progress simulation
            progress_bar = st.progress(0.3)
            st.caption("🔄 Processing... (Auto-refreshing every 5 seconds)")
            
            # Show generation details while waiting
            st.markdown("### 🔧 Generation Settings")
            if st.session_state.generation_status:
                gen_info = st.session_state.generation_status
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Duration:** 8 seconds")
                    st.write(f"**Aspect Ratio:** {gen_info.get('aspect_ratio', 'N/A')}")
                    st.write(f"**Resolution:** {gen_info.get('resolution', 'N/A')}")
                
                with col2:
                    st.write(f"**Audio:** {'Enabled' if gen_info.get('generate_audio') else 'Disabled'}")
                    st.write(f"**Enhancement:** {'Yes' if gen_info.get('enhance_prompt') else 'No'}")
                    if 'estimated_cost' in gen_info:
                        cost_info = gen_info['estimated_cost']
                        st.write(f"**Est. Credits:** ~{cost_info.get('estimated_credits', 'Unknown')}")
        
        elif current_status == 'failed':
            st.error("❌ Video generation failed")
            
            error_msg = status_result.get('error', 'Unknown error occurred')
            st.error(f"**Error Details:** {error_msg}")
            
            st.markdown("### 🔧 Troubleshooting")
            st.info("""
            **Common solutions:**
            - Check your FAL.ai API key and credits
            - Ensure your prompt meets content guidelines
            - Try reducing complexity or length
            - Contact support if the issue persists
            """)
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔄 Retry Generation", type="primary", use_container_width=True):
                    st.session_state.current_step = "submit"
                    st.rerun()
            with col2:
                if st.button("📝 Edit Prompt", use_container_width=True):
                    st.session_state.current_step = "review"
                    st.rerun()
        
        else:
            st.warning(f"⚠️ Status: {current_status}")
            st.info("Checking status... Please wait.")
        
    except Exception as e:
        st.error(f"❌ Error checking status: {e}")
        if st.button("🔄 Retry Status Check"):
            st.rerun()


def show_analytics_dashboard():
    """Show analytics and usage statistics."""
    st.markdown("### � Usage Analytics")
    
    try:
        # Get user session data
        if st.session_state.agent.user_session:
            session_data = st.session_state.agent.session_manager.get_user_session_summary(
                st.session_state.agent.user_id
            )
            
            if session_data:
                # Usage metrics
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    total_videos = len(session_data.get('video_requests', []))
                    st.metric("Total Videos", total_videos)
                
                with col2:
                    completed_videos = len([v for v in session_data.get('video_requests', []) 
                                          if v.get('status') == 'completed'])
                    st.metric("Completed", completed_videos)
                
                with col3:
                    # Calculate success rate
                    success_rate = (completed_videos / total_videos * 100) if total_videos > 0 else 0
                    st.metric("Success Rate", f"{success_rate:.1f}%")
                
                with col4:
                    # Estimate total credits used
                    total_credits = sum([
                        1.5 if v.get('resolution') == '1080p' else 1.0
                        for v in session_data.get('video_requests', [])
                        if v.get('status') == 'completed'
                    ])
                    st.metric("Est. Credits Used", f"{total_credits:.1f}")
                
                # Recent activity
                st.markdown("### �📊 Recent Activity")
                video_requests = session_data.get('video_requests', [])
                if video_requests:
                    # Sort by creation time (most recent first)
                    sorted_videos = sorted(video_requests, 
                                         key=lambda x: x.get('created_at', ''), 
                                         reverse=True)[:10]
                    
                    for video in sorted_videos:
                        col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
                        
                        with col1:
                            description = video.get('description', 'No description')[:50]
                            st.write(f"**{description}...**")
                        
                        with col2:
                            status_icons = {
                                'completed': '🟢',
                                'failed': '🔴',
                                'processing': '🟡'
                            }
                            status = video.get('status', 'unknown')
                            st.write(f"{status_icons.get(status, '⚪')} {status}")
                        
                        with col3:
                            resolution = video.get('resolution', 'N/A')
                            st.write(resolution)
                        
                        with col4:
                            created_at = video.get('created_at', '')
                            if created_at:
                                # Show relative time
                                st.write(created_at[:10])  # Just date part
                
                # Usage patterns
                st.markdown("### 🎯 Usage Patterns")
                
                # Resolution preference
                resolutions = [v.get('resolution', 'unknown') for v in video_requests]
                if resolutions:
                    resolution_counts = {}
                    for res in resolutions:
                        resolution_counts[res] = resolution_counts.get(res, 0) + 1
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Resolution Preferences:**")
                        for res, count in resolution_counts.items():
                            percentage = (count / len(resolutions)) * 100
                            st.write(f"- {res}: {count} videos ({percentage:.1f}%)")
                    
                    with col2:
                        # Audio usage
                        audio_enabled = len([v for v in video_requests 
                                           if v.get('generate_audio', True)])
                        audio_percentage = (audio_enabled / len(video_requests)) * 100 if video_requests else 0
                        st.markdown("**Audio Usage:**")
                        st.write(f"- With Audio: {audio_enabled} videos ({audio_percentage:.1f}%)")
                        st.write(f"- Without Audio: {len(video_requests) - audio_enabled} videos ({100 - audio_percentage:.1f}%)")
            
            else:
                st.info("No analytics data available yet. Generate some videos to see your usage statistics!")
        
        else:
            st.warning("Session management not available. Analytics require user authentication.")
    
    except Exception as e:
        st.error(f"Error loading analytics: {e}")


def show_queue_manager():
    """Show queue management and active requests."""
    st.markdown("### 🗂️ Queue Manager")
    
    try:
        if st.session_state.agent.user_session:
            # Get all video requests
            session_data = st.session_state.agent.session_manager.get_user_session_summary(
                st.session_state.agent.user_id
            )
            
            if session_data:
                video_requests = session_data.get('video_requests', [])
                
                # Filter active requests (processing, submitted, queued)
                active_requests = [v for v in video_requests 
                                 if v.get('status') in ['processing', 'submitted', 'queued']]
                
                if active_requests:
                    st.markdown(f"### ⚡ Active Requests ({len(active_requests)})")
                    
                    for idx, video in enumerate(active_requests):
                        with st.expander(f"🎬 Request {idx + 1}: {video.get('request_id', 'Unknown')[:12]}..."):
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                st.write(f"**Description:** {video.get('description', 'No description')[:100]}...")
                                st.write(f"**Status:** {video.get('status', 'Unknown')}")
                                st.write(f"**Created:** {video.get('created_at', 'Unknown')}")
                            
                            with col2:
                                st.write(f"**Resolution:** {video.get('resolution', 'Unknown')}")
                                st.write(f"**Aspect Ratio:** {video.get('aspect_ratio', 'Unknown')}")
                                st.write(f"**Audio:** {'Yes' if video.get('generate_audio') else 'No'}")
                            
                            # Action buttons
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                if st.button(f"🔄 Check Status", key=f"check_{video['request_id']}"):
                                    st.session_state.video_request_id = video['request_id']
                                    st.rerun()
                            
                            with col2:
                                if st.button(f"👁️ Monitor", key=f"monitor_{video['request_id']}"):
                                    st.session_state.video_request_id = video['request_id']
                                    st.session_state.current_step = "status"
                                    st.rerun()
                            
                            with col3:
                                if video.get('status') == 'failed':
                                    if st.button(f"🔄 Retry", key=f"retry_{video['request_id']}"):
                                        # Implement retry logic
                                        st.info("Retry functionality coming soon!")
                
                else:
                    st.info("No active requests in queue.")
                
                # Completed requests summary
                completed_requests = [v for v in video_requests if v.get('status') == 'completed']
                failed_requests = [v for v in video_requests if v.get('status') == 'failed']
                
                st.markdown("### 📊 Queue Statistics")
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Active", len(active_requests))
                with col2:
                    st.metric("Completed", len(completed_requests))
                with col3:
                    st.metric("Failed", len(failed_requests))
                with col4:
                    st.metric("Total", len(video_requests))
            
            else:
                st.info("No queue data available.")
        
        else:
            st.warning("Queue management requires user session.")
    
    except Exception as e:
        st.error(f"Error loading queue data: {e}")


def show_enhanced_media_library():
    """Enhanced media library with both videos and images, better organization and local file support."""
    st.markdown("### 📚 Media Library")
    
    # Tabs for different content types
    tab1, tab2, tab3 = st.tabs(["🎬 Videos", "🖼️ Images", "📊 Analytics"])
    
    with tab1:
        show_video_library_content()
    
    with tab2:
        show_image_library_content()
    
    with tab3:
        show_media_analytics()


def show_video_library_content():
    """Show video library content."""
    st.markdown("#### 🎬 Video Collection")
    
    # Add auto-refresh and management buttons
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("🔄 Refresh Videos", help="Refresh video library and download any missing videos", key="video_refresh"):
            try:
                # Import and run auto-download
                import sys
                sys.path.append('.')
                from utils.video_manager import EnhancedVideoManager
                
                manager = EnhancedVideoManager()
                results = manager.auto_download_completed_videos(st.session_state.agent.user_id)
                
                if results.get('downloaded', 0) > 0:
                    st.success(f"✅ Downloaded {results['downloaded']} new videos!")
                elif results.get('total_found', 0) == 0:
                    st.info("📄 No new videos to download")
                else:
                    st.info(f"📄 All {results['total_found']} videos already downloaded")
                    
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error refreshing video library: {e}")
                st.info("💡 Try generating a new video if the library appears empty")

    with col2:
        if st.button("📊 Video Stats", help="Show detailed video statistics"):
            try:
                from utils.video_manager import EnhancedVideoManager
                manager = EnhancedVideoManager()
                summary = manager.get_video_library_summary()
                
                st.info(f"📊 **Video Library Summary:**\n"
                       f"- Total videos: {summary.get('total_videos', 0)}\n"
                       f"- Storage used: {summary.get('total_size_mb', 0):.1f} MB")
            except Exception as e:
                st.error(f"Error getting video stats: {e}")
    
    with col3:
        if st.button("📝 Prompt Summary", help="View prompt usage statistics"):
            # Show prompt statistics in expander
            with st.expander("📝 Prompt Usage Statistics", expanded=True):
                try:
                    # Get video data for analysis
                    if st.session_state.agent and st.session_state.agent.user_session:
                        session_data = st.session_state.agent.session_manager.get_user_session_summary(
                            st.session_state.agent.user_id
                        )
                        
                        if session_data:
                            video_requests = session_data.get('video_requests', [])
                            
                            # Analyze prompt types
                            text_to_video_count = len([v for v in video_requests if v.get('video_type') == 'text-to-video'])
                            image_to_video_count = len([v for v in video_requests if v.get('video_type') == 'image-to-video'])
                            json_prompts = len([v for v in video_requests if v.get('prompt_format') == 'JSON'])
                            yaml_prompts = len([v for v in video_requests if v.get('prompt_format') == 'YAML'])
                            enhanced_prompts = len([v for v in video_requests if v.get('enhance_prompt', False)])
                            
                            col1_stats, col2_stats = st.columns(2)
                            
                            with col1_stats:
                                st.markdown("**Generation Types:**")
                                st.write(f"📝 Text-to-Video: {text_to_video_count}")
                                st.write(f"🖼️ Image-to-Video: {image_to_video_count}")
                                st.write(f"🚀 Enhanced: {enhanced_prompts}")
                            
                            with col2_stats:
                                st.markdown("**Prompt Formats:**")
                                st.write(f"📊 JSON Format: {json_prompts}")
                                st.write(f"📄 YAML Format: {yaml_prompts}")
                                st.write(f"📚 Total Videos: {len(video_requests)}")
                            
                            # Show most common styles/preferences
                            styles = [v.get('style_preferences', '') for v in video_requests if v.get('style_preferences')]
                            if styles:
                                st.markdown("**Common Styles Used:**")
                                # Simple frequency count of style keywords
                                from collections import Counter
                                style_words = []
                                for style in styles:
                                    style_words.extend(style.lower().split())
                                common_styles = Counter([word for word in style_words if len(word) > 3])
                                
                                for word, count in common_styles.most_common(5):
                                    st.write(f"• {word}: {count} times")
                        else:
                            st.info("No video data available for analysis")
                    else:
                        st.warning("User session not available")
                        
                except Exception as e:
                    st.error(f"Error analyzing prompts: {e}")
    
    with col4:
        if st.button("🗂️ Open Videos Folder", help="Show local videos directory"):
            import os
            videos_path = "data/videos/completed"
            if os.path.exists(videos_path):
                st.success(f"📁 Videos stored in: `{os.path.abspath(videos_path)}`")
            else:
                st.warning("📁 Videos directory not found")
    
    with col4:
        if st.button("🧹 Clean Temp", help="Clean up temporary files"):
            try:
                from utils.video_manager import EnhancedVideoManager
                manager = EnhancedVideoManager()
                results = manager.cleanup_temp_files()
                st.success(f"🧹 Cleaned {results.get('cleaned_count', 0)} temp files")
            except Exception as e:
                st.error(f"Error cleaning: {e}")
    
    try:
        if st.session_state.agent.user_session:
            session_data = st.session_state.agent.session_manager.get_user_session_summary(
                st.session_state.agent.user_id
            )
            
            if session_data:
                video_requests = session_data.get('video_requests', [])
                
                # Check for local video files
                import os
                from pathlib import Path
                videos_dir = Path("data/videos/completed")
                local_videos = []
                if videos_dir.exists():
                    local_videos = list(videos_dir.glob("*.mp4"))
                
                # Display local video count
                st.markdown(f"**Session Videos: {len(video_requests)} | Local Files: {len(local_videos)}**")
                
                # Filter and sorting options
                col1, col2, col3 = st.columns(3)
                with col1:
                    status_filter = st.selectbox(
                        "Filter by Status:",
                        ["All", "Completed", "Failed", "Processing"]
                    )
                
                with col2:
                    resolution_filter = st.selectbox(
                        "Filter by Resolution:",
                        ["All", "720p", "1080p"]
                    )
                
                with col3:
                    sort_by = st.selectbox(
                        "Sort by:",
                        ["Newest First", "Oldest First", "Status"]
                    )
                
                # Apply filters
                filtered_videos = video_requests.copy()
                
                if status_filter != "All":
                    filtered_videos = [v for v in filtered_videos 
                                     if v.get('status', '').lower() == status_filter.lower()]
                
                if resolution_filter != "All":
                    filtered_videos = [v for v in filtered_videos 
                                     if v.get('resolution') == resolution_filter]
                
                # Apply sorting
                if sort_by == "Newest First":
                    filtered_videos.sort(key=lambda x: x.get('created_at', ''), reverse=True)
                elif sort_by == "Oldest First":
                    filtered_videos.sort(key=lambda x: x.get('created_at', ''))
                elif sort_by == "Status":
                    filtered_videos.sort(key=lambda x: x.get('status', ''))
                
                # Display videos with enhanced local file support
                if filtered_videos:
                    st.markdown(f"**Showing {len(filtered_videos)} videos**")
                    
                    for idx, video in enumerate(filtered_videos):
                        with st.container():
                            col1, col2, col3, col4 = st.columns([3, 1, 1, 2])
                            
                            # Check if video has local file
                            request_id = video.get('request_id', '')
                            local_file = None
                            for local_video in local_videos:
                                if request_id[:8] in local_video.name:
                                    local_file = local_video
                                    break
                            
                            with col1:
                                description = video.get('description', 'No description')[:80]
                                st.write(f"**{description}...**")
                                st.caption(f"ID: {request_id[:12]}...")
                                
                                # Show local file status
                                if local_file:
                                    file_size = local_file.stat().st_size / (1024*1024)
                                    st.caption(f"💾 Local: {file_size:.1f} MB")
                                else:
                                    st.caption("📁 Not downloaded locally")
                                
                                # Add prompt preview button
                                if st.button(f"📝 View Full Prompt", key=f"prompt_{idx}_{request_id[:8]}", help="View complete generation prompt"):
                                    with st.expander(f"📝 Full Prompt for {request_id[:12]}...", expanded=True):
                                        st.markdown("### 📋 Generation Details")
                                        
                                        # Show full description
                                        full_description = video.get('description', 'No description available')
                                        st.markdown("**Full Description:**")
                                        st.write(full_description)
                                        
                                        # Show prompt content (JSON or YAML)
                                        if video.get('prompt_data'):
                                            st.markdown("**Generated Prompt:**")
                                            prompt_data = video.get('prompt_data')
                                            
                                            # Handle different prompt formats
                                            if isinstance(prompt_data, dict):
                                                # JSON format
                                                if 'metadata' in prompt_data or 'timeline' in prompt_data:
                                                    st.json(prompt_data)
                                                else:
                                                    st.code(str(prompt_data), language="json")
                                            elif isinstance(prompt_data, str):
                                                # Try to parse as JSON first, fallback to YAML
                                                try:
                                                    import json
                                                    parsed_prompt = json.loads(prompt_data)
                                                    st.json(parsed_prompt)
                                                except:
                                                    # Display as YAML or plain text
                                                    if prompt_data.strip().startswith('{'):
                                                        st.code(prompt_data, language="json")
                                                    else:
                                                        st.code(prompt_data, language="yaml")
                                            else:
                                                st.code(str(prompt_data), language="text")
                                        
                                        # Show generation parameters
                                        st.markdown("**Generation Parameters:**")
                                        param_col1, param_col2 = st.columns(2)
                                        
                                        with param_col1:
                                            st.write(f"• **Video Type:** {video.get('video_type', 'text-to-video')}")
                                            st.write(f"• **Resolution:** {video.get('resolution', 'Unknown')}")
                                            st.write(f"• **Aspect Ratio:** {video.get('aspect_ratio', 'Unknown')}")
                                            st.write(f"• **Duration:** {video.get('duration', 8)} seconds")
                                        
                                        with param_col2:
                                            st.write(f"• **Audio Generated:** {'Yes' if video.get('generate_audio') else 'No'}")
                                            st.write(f"• **Enhancement:** {'Yes' if video.get('enhance_prompt') else 'No'}")
                                            st.write(f"• **Created:** {video.get('created_at', 'Unknown')}")
                                            st.write(f"• **Status:** {video.get('status', 'Unknown')}")
                                        
                                        # Show image-to-video specific details
                                        if video.get('video_type') == 'image-to-video':
                                            st.markdown("**Image-to-Video Details:**")
                                            if video.get('image_url'):
                                                st.write(f"• **Image URL:** {video.get('image_url')}")
                                            if video.get('image_description'):
                                                st.write(f"• **Image Description:** {video.get('image_description')}")
                                            if video.get('animation_prompt'):
                                                st.markdown("**Animation Prompt:**")
                                                st.write(video.get('animation_prompt'))
                                        
                                        # Show additional metadata if available
                                        if video.get('style_preferences'):
                                            st.markdown("**Style Preferences:**")
                                            st.write(video.get('style_preferences'))
                                        
                                        if video.get('negative_prompt'):
                                            st.markdown("**Negative Prompt:**")
                                            st.write(video.get('negative_prompt'))
                                        
                                        # Show FAL.ai response data if available
                                        if video.get('fal_response'):
                                            with st.expander("🔧 Technical Details (FAL.ai Response)", expanded=False):
                                                st.json(video.get('fal_response'))
                            
                            with col2:
                                status_icons = {
                                    'completed': '🟢',
                                    'failed': '🔴',
                                    'processing': '🟡'
                                }
                                status = video.get('status', 'unknown')
                                st.write(f"{status_icons.get(status, '⚪')} {status.title()}")
                            
                            with col3:
                                st.write(f"**{video.get('resolution', 'Unknown')}**")
                                audio = "🔊" if video.get('generate_audio') else "🔇"
                                st.write(audio)
                            
                            with col4:
                                # Enhanced action buttons
                                if video.get('status') == 'completed':
                                    if local_file:
                                        # Show local video preview directly
                                        with st.expander(f"▶️ Preview Video", expanded=False):
                                            try:
                                                st.video(str(local_file))
                                            except Exception as e:
                                                st.error(f"Error playing video: {e}")
                                                st.write(f"File path: {local_file}")
                                        
                                        # Option to re-download
                                        if st.button(f"🔄 Re-download", key=f"redl_{idx}_{request_id[:8]}", help="Download fresh copy from FAL.ai"):
                                            if video.get('video_url'):
                                                st.markdown(f"[Download from FAL.ai]({video['video_url']})")
                                    else:
                                        # Download from URL
                                        if video.get('video_url'):
                                            col4a, col4b = st.columns(2)
                                            with col4a:
                                                if st.button(f"📥 Download", key=f"dl_{idx}_{request_id[:8]}", help="Download to local library"):
                                                    try:
                                                        # Trigger manual download
                                                        download_result = st.session_state.agent.session_manager.download_and_store_video(
                                                            request_id, video['video_url']
                                                        )
                                                        if download_result:
                                                            st.success("✅ Downloaded!")
                                                            st.rerun()
                                                        else:
                                                            st.error("❌ Download failed")
                                                    except Exception as e:
                                                        st.error(f"❌ Error: {e}")
                                            
                                            with col4b:
                                                # Direct link to FAL.ai video
                                                st.markdown(f"[� View Online]({video['video_url']})")
                                
                                # View details button (always available)
                                if st.button(f"👁️ Details", key=f"view_{idx}_{request_id[:8]}", help="View detailed status"):
                                    st.session_state.video_request_id = request_id
                                    st.rerun()
                            
                            st.divider()
                
                # Show local videos that might not be in session
                if local_videos:
                    st.markdown("### 📁 Local Videos Not in Session")
                    session_request_ids = [v.get('request_id', '')[:8] for v in video_requests]
                    orphaned_videos = [v for v in local_videos 
                                     if not any(rid in v.name for rid in session_request_ids)]
                    
                    if orphaned_videos:
                        for video_file in orphaned_videos:
                            with st.container():
                                col1, col2, col3 = st.columns([2, 1, 1])
                                
                                with col1:
                                    st.write(f"**{video_file.name}**")
                                    file_size = video_file.stat().st_size / (1024*1024)
                                    st.caption(f"Size: {file_size:.1f} MB")
                                
                                with col2:
                                    if st.button(f"▶️ Play", key=f"orphan_play_{video_file.stem}"):
                                        st.video(str(video_file))
                                
                                with col3:
                                    metadata_file = video_file.with_suffix('.json')
                                    if metadata_file.exists():
                                        if st.button(f"📋 Info", key=f"orphan_info_{video_file.stem}"):
                                            try:
                                                import json
                                                with open(metadata_file, 'r') as f:
                                                    metadata = json.load(f)
                                                
                                                with st.expander(f"📋 Metadata for {video_file.name}", expanded=True):
                                                    st.markdown("### 📄 Video Metadata")
                                                    
                                                    # Show basic info
                                                    if 'original_metadata' in metadata:
                                                        original = metadata['original_metadata']
                                                        
                                                        if original.get('description'):
                                                            st.markdown("**Description:**")
                                                            st.write(original['description'])
                                                        
                                                        # Show prompt if available
                                                        if original.get('prompt_data'):
                                                            st.markdown("**Generated Prompt:**")
                                                            prompt_data = original['prompt_data']
                                                            
                                                            if isinstance(prompt_data, dict):
                                                                st.json(prompt_data)
                                                            elif isinstance(prompt_data, str):
                                                                try:
                                                                    import json
                                                                    parsed_prompt = json.loads(prompt_data)
                                                                    st.json(parsed_prompt)
                                                                except:
                                                                    st.code(prompt_data, language="yaml")
                                                            else:
                                                                st.code(str(prompt_data), language="text")
                                                        
                                                        # Show generation settings
                                                        st.markdown("**Settings:**")
                                                        settings_col1, settings_col2 = st.columns(2)
                                                        
                                                        with settings_col1:
                                                            st.write(f"• **Type:** {original.get('video_type', 'Unknown')}")
                                                            st.write(f"• **Resolution:** {original.get('resolution', 'Unknown')}")
                                                            st.write(f"• **Duration:** {original.get('duration', 'Unknown')} sec")
                                                        
                                                        with settings_col2:
                                                            st.write(f"• **Audio:** {'Yes' if original.get('generate_audio') else 'No'}")
                                                            st.write(f"• **Created:** {original.get('created_at', 'Unknown')}")
                                                            st.write(f"• **Status:** {original.get('status', 'Unknown')}")
                                                    
                                                    # Show full metadata in expandable section
                                                    with st.expander("🔧 Complete Metadata", expanded=False):
                                                        st.json(metadata)
                                                        
                                            except Exception as e:
                                                st.error(f"Error reading metadata: {e}")
                                    else:
                                        if st.button(f"❓ No Info", key=f"orphan_noinfo_{video_file.stem}", disabled=True):
                                            st.info("No metadata file found for this video")
                                
                                st.divider()
                    else:
                        st.info("All local videos are properly tracked in your session.")
                
                else:
                    st.info("No videos match the current filters.")
            
            else:
                st.info("No videos in library yet.")
        
        else:
            st.warning("Video library requires user session.")
    
    except Exception as e:
        st.error(f"Error loading video library: {e}")
    
    request_id = st.session_state.video_request_id
    
    # Only show status check if we have a valid request ID
    if request_id:
        # Status check
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown(f"### Request ID: `{request_id}`")
            
            # Auto-refresh button
            if st.button("🔄 Check Status", type="primary", key="main_check_status"):
                try:
                    # Use the enhanced status check with session management
                    status_result = st.session_state.agent.check_video_status(request_id)
                    st.session_state.generation_status = status_result
                    
                    if status_result["success"]:
                        status = status_result["status"]
                        
                        if status == "completed":
                            st.success("🎉 Video generation completed!")
                            if status_result["video_url"]:
                                st.markdown(f"### 📥 Download Your Video")
                                
                                col1a, col1b = st.columns(2)
                                with col1a:
                                    st.markdown(f"[**📁 Download Video**]({status_result['video_url']})")
                                
                                with col1b:
                                    if st.button("💾 Save to Local Storage"):
                                        download_result = st.session_state.agent.download_video(request_id)
                                        if download_result["success"]:
                                            st.success(f"✅ Video saved: {download_result['local_path']}")
                                        else:
                                            st.error(f"❌ Download failed: {download_result['error']}")
                                
                                # Show video if possible
                                try:
                                    # Add unique key to prevent caching issues
                                    video_key = f"video_{status_result.get('request_id', 'unknown')}_{int(time.time())}"
                                    st.video(status_result["video_url"], key=video_key)
                                except:
                                    st.info("Preview not available, but download link works!")
                                    
                                # Update session state
                                st.session_state.video_history = st.session_state.agent.get_user_video_history()
                        
                        elif status == "failed":
                            st.error(f"❌ Generation failed: {status_result.get('error', 'Unknown error')}")
                        
                        elif status in ["submitted", "processing", "in_progress"]:
                            st.info(f"⏳ Status: {status.title()} - Please wait...")
                            st.markdown("*Refresh this page in a few moments to check progress*")
                        
                        else:
                            st.warning(f"⚠️ Unknown status: {status}")
                    
                    else:
                        st.error(f"❌ Status check failed: {status_result['error']}")
                
                except Exception as e:
                    st.error(f"❌ Error checking status: {e}")
            
            # Show current status if available
            if st.session_state.generation_status:
                status_info = st.session_state.generation_status
                
                with st.expander("📊 Detailed Status Information"):
                    st.json(status_info)
        
        with col2:
            st.markdown("### 🔄 Next Steps")
            
            if st.button("� Create New Project", use_container_width=True):
                # Reset workflow state but keep session
                st.session_state.current_step = "input"
                st.session_state.generated_prompt = None
                st.session_state.final_prompt = None
                st.session_state.video_request_id = None
                st.session_state.generation_status = None
                st.rerun()
            
            if st.button("📚 View All Videos", use_container_width=True):
                st.session_state.show_video_library = True
                st.rerun()
            
            st.markdown("### ⏱️ Typical Times")
            st.info("""
            - **Submitted:** Immediate
        - **Processing:** 1-2 minutes
        - **Completed:** 2-5 minutes
        
        Refresh every 30-60 seconds
        """)
        
        # Show video queue status
        if hasattr(st.session_state, 'active_videos'):
            active_count = len(st.session_state.active_videos)
            if active_count > 0:
                st.markdown(f"### 🎬 Queue Status")
                st.info(f"You have {active_count} video(s) processing")

    # Analytics modal
    if getattr(st.session_state, 'show_analytics', False):
        with st.expander("📊 User Analytics", expanded=True):
            try:
                analytics = st.session_state.agent.get_user_analytics()
                
                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("Total Videos", analytics.get('total_videos_requested', 0))
                with col_b:
                    st.metric("Completed", analytics.get('videos_completed', 0))
                with col_c:
                    success_rate = analytics.get('success_rate', 0)
                    st.metric("Success Rate", f"{success_rate:.1%}")
                
                st.markdown("**Detailed Analytics:**")
                st.json(analytics)
                
                if st.button("Close Analytics"):
                    st.session_state.show_analytics = False
                    st.rerun()
                    
            except Exception as e:
                st.error(f"Failed to load analytics: {e}")

    # Video Library modal
    if getattr(st.session_state, 'show_video_library', False):
        with st.expander("📚 Video Library", expanded=True):
            try:
                video_history = st.session_state.agent.get_user_video_history()
                
                if video_history:
                    for video in video_history:
                        with st.container():
                            col_vid1, col_vid2, col_vid3 = st.columns([2, 1, 1])
                            
                            with col_vid1:
                                st.markdown(f"**{video['description'][:50]}...**")
                                st.markdown(f"*{video['created_at'][:16]} • {video['duration']}s • {video['aspect_ratio']}*")
                            
                            with col_vid2:
                                status_color = {
                                    'completed': '🟢',
                                    'failed': '🔴',
                                    'processing': '🟡',
                                    'submitted': '🟡'
                                }
                                st.markdown(f"{status_color.get(video['status'], '⚪')} {video['status'].title()}")
                            
                            with col_vid3:
                                if video['status'] == 'completed' and video['video_url']:
                                    st.markdown(f"[📁 Download]({video['video_url']})")
                                elif video['status'] in ['processing', 'submitted']:
                                    if st.button(f"🔄 Check", key=f"check_{video['request_id']}"):
                                        st.session_state.video_request_id = video['request_id']
                                        st.rerun()
                            
                            st.divider()
                else:
                    st.info("No videos in your library yet.")
                
                if st.button("Close Library"):
                    st.session_state.show_video_library = False
                    st.rerun()
                    
            except Exception as e:
                st.error(f"Failed to load video library: {e}")


def main():
    """Main Streamlit app."""
    setup_page_config()
    initialize_session_state()
    
    # TEMPORARILY DISABLED: Authentication check (can be re-enabled later)
    # if not st.session_state.authenticated:
    #     authenticate_user()
    #     return
    
    # Auto-authenticate for development (remove when re-enabling auth)
    if not st.session_state.authenticated:
        st.session_state.authenticated = True
        st.session_state.username = "admin"  # Default username for development
    
    # Initialize agent
    if not initialize_agent():
        return
    
    # Show sidebar
    show_sidebar()
    
    # Route to appropriate step
    if st.session_state.current_step == "input":
        step_input_preferences()
    elif st.session_state.current_step == "generate":
        step_generate_prompt()
    elif st.session_state.current_step == "generate_image_prompt":
        step_generate_image_prompt()
    elif st.session_state.current_step == "process_image_editing":
        step_process_image_editing()
    elif st.session_state.current_step == "review":
        step_review_edit()
    elif st.session_state.current_step == "review_image_prompt":
        step_review_image_prompt()
    elif st.session_state.current_step == "submit":
        step_submit_video()
    elif st.session_state.current_step == "submit_image_video":
        step_submit_image_video()
    elif st.session_state.current_step == "status":
        step_check_status()
    else:
        st.error("❌ Unknown workflow step")


def show_image_library_content():
    """Show image library content."""
    st.markdown("#### 🖼️ Image Collection")
    
    # Add management buttons
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("🔄 Refresh Images", help="Refresh image library and download any missing images", key="image_refresh"):
            try:
                # Get all image requests and download any missing local files
                if st.session_state.agent.user_session:
                    session_data = st.session_state.agent.session_manager.get_user_session_summary(
                        st.session_state.agent.user_id
                    )
                    
                    if session_data:
                        image_requests = session_data.get('image_requests', [])
                        downloaded_count = 0
                        
                        for img_req in image_requests:
                            if img_req.get('status') == 'completed' and img_req.get('output_image_urls'):
                                if not img_req.get('local_image_paths'):
                                    # Download missing images
                                    local_paths = st.session_state.agent.session_manager.download_and_store_images(
                                        request_id=img_req['request_id'],
                                        image_urls=img_req['output_image_urls']
                                    )
                                    if local_paths:
                                        downloaded_count += len(local_paths)
                        
                        if downloaded_count > 0:
                            st.success(f"✅ Downloaded {downloaded_count} new images!")
                        else:
                            st.info("📄 All images already downloaded")
                    else:
                        st.info("📄 No image data found")
                        
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error refreshing image library: {e}")

    with col2:
        if st.button("� Recover Missing Images", help="Scan filesystem and recover missing image requests", key="recover_images"):
            try:
                if st.session_state.agent.user_session:
                    # Get current session data
                    session_data = st.session_state.agent.session_manager.get_user_session_summary(
                        st.session_state.agent.user_id
                    )
                    
                    # Scan filesystem for images
                    import os
                    images_dir = "data/images/completed"
                    recovered_count = 0
                    
                    if os.path.exists(images_dir):
                        image_files = [f for f in os.listdir(images_dir) 
                                     if f.endswith(('.jpg', '.png', '.jpeg')) and st.session_state.agent.user_id in f]
                        
                        existing_request_ids = [req.get('request_id', '') for req in session_data.get('image_requests', [])]
                        
                        for image_file in image_files:
                            # Parse filename: 20250904_171118_8c6976e5_fal_crea_0.jpg
                            try:
                                parts = image_file.split('_')
                                if len(parts) >= 4:
                                    date_part = parts[0]
                                    time_part = parts[1] 
                                    user_part = parts[2]
                                    operation_part = parts[3]
                                    
                                    # Extract request ID and operation
                                    if 'fal_edit' in operation_part:
                                        operation = 'edit'
                                        request_id = f"fal_edit_{date_part}_{time_part}"
                                    elif 'fal_crea' in operation_part:
                                        operation = 'create'
                                        request_id = f"fal_create_{date_part}_{time_part}"
                                    else:
                                        continue
                                    
                                    # Skip if already exists in session
                                    if any(request_id in existing_id for existing_id in existing_request_ids):
                                        continue
                                    
                                    # Create recovery image request
                                    image_url = f"file:///{os.path.abspath(os.path.join(images_dir, image_file))}"
                                    
                                    recovery_request = {
                                        'request_id': request_id,
                                        'operation': operation,
                                        'prompt': f"Recovered {operation} request from filesystem",
                                        'input_image_urls': [],
                                        'output_image_urls': [image_url],
                                        'editing_intent': 'recovered',
                                        'status': 'completed',
                                        'created_at': f"20{date_part[:2]}-{date_part[2:4]}-{date_part[4:6]}T{time_part[:2]}:{time_part[2:4]}:{time_part[4:6]}",
                                        'description': f"Recovered {operation} image from filesystem",
                                        'local_image_paths': [os.path.join(images_dir, image_file)]
                                    }
                                    
                                    # Add to session manually
                                    session = st.session_state.agent.user_session
                                    session.image_requests.append(recovery_request)
                                    recovered_count += 1
                                    
                            except Exception as e:
                                st.error(f"Error processing {image_file}: {e}")
                        
                        if recovered_count > 0:
                            # Save the updated session
                            st.session_state.agent.session_manager._save_session(session)
                            st.success(f"✅ Recovered {recovered_count} missing image requests!")
                            st.rerun()
                        else:
                            st.info("📄 No missing images to recover")
                    else:
                        st.warning("📁 Images directory not found")
                else:
                    st.error("❌ User session not available")
                    
            except Exception as e:
                st.error(f"❌ Error recovering images: {e}")
                st.exception(e)
            try:
                if st.session_state.agent.user_session:
                    session_data = st.session_state.agent.session_manager.get_user_session_summary(
                        st.session_state.agent.user_id
                    )
                    
                    if session_data:
                        image_requests = session_data.get('image_requests', [])
                        total_images = sum(len(img.get('output_image_urls', [])) for img in image_requests)
                        completed_requests = len([img for img in image_requests if img.get('status') == 'completed'])
                        
                        st.info(f"📊 **Image Library Summary:**\n"
                               f"- Total requests: {len(image_requests)}\n"
                               f"- Completed: {completed_requests}\n"
                               f"- Total images: {total_images}")
                    else:
                        st.info("No image data available")
                else:
                    st.warning("User session not available")
            except Exception as e:
                st.error(f"Error getting image stats: {e}")

    with col3:
        if st.button("🗂️ Open Images Folder", help="Show local images directory"):
            import os
            images_path = "data/images/completed"
            if os.path.exists(images_path):
                st.success(f"📁 Images stored in: `{os.path.abspath(images_path)}`")
            else:
                st.warning("📁 Images directory not found")

    # Display images
    try:
        if st.session_state.agent.user_session:
            session_data = st.session_state.agent.session_manager.get_user_session_summary(
                st.session_state.agent.user_id
            )
            
            # DEBUG: Show session information
            with st.expander("🔍 Debug: Session Information", expanded=False):
                st.write(f"**User ID:** {st.session_state.agent.user_id}")
                st.write(f"**Session ID:** {st.session_state.agent.user_session.session_id if st.session_state.agent.user_session else 'None'}")
                if session_data:
                    st.write(f"**Image Requests Count:** {len(session_data.get('image_requests', []))}")
                    st.write(f"**Video Requests Count:** {len(session_data.get('video_requests', []))}")
                    # Show first few image requests for debugging
                    image_requests = session_data.get('image_requests', [])
                    if image_requests:
                        st.write("**First Image Request:**")
                        st.json(image_requests[0])
                    else:
                        st.warning("No image requests found in session data")
                        
                        # Check if there are images in the filesystem
                        import os
                        images_dir = "data/images/completed"
                        if os.path.exists(images_dir):
                            image_files = [f for f in os.listdir(images_dir) if f.endswith(('.jpg', '.png', '.jpeg'))]
                            st.write(f"**Images in filesystem:** {len(image_files)}")
                            if image_files:
                                st.write("**File names:**")
                                for f in image_files[:5]:  # Show first 5
                                    st.write(f"- {f}")
                else:
                    st.error("No session data available")
            
            if session_data:
                image_requests = session_data.get('image_requests', [])
                
                if image_requests:
                    st.markdown(f"**Total Image Requests: {len(image_requests)}**")
                    
                    # Filter options
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        status_filter = st.selectbox(
                            "Filter by Status:",
                            ["All", "Completed", "Failed", "Processing"],
                            key="image_status_filter"
                        )
                    
                    with col2:
                        operation_filter = st.selectbox(
                            "Filter by Operation:",
                            ["All", "Edit", "Create"],
                            key="image_operation_filter"
                        )
                    
                    with col3:
                        sort_by = st.selectbox(
                            "Sort by:",
                            ["Newest First", "Oldest First", "Operation"],
                            key="image_sort_by"
                        )
                    
                    # Apply filters
                    filtered_images = image_requests.copy()
                    
                    if status_filter != "All":
                        filtered_images = [img for img in filtered_images 
                                         if img.get('status', '').lower() == status_filter.lower()]
                    
                    if operation_filter != "All":
                        filtered_images = [img for img in filtered_images 
                                         if img.get('operation', '').lower() == operation_filter.lower()]
                    
                    # Sort
                    if sort_by == "Newest First":
                        filtered_images.sort(key=lambda x: x.get('created_at', ''), reverse=True)
                    elif sort_by == "Oldest First":
                        filtered_images.sort(key=lambda x: x.get('created_at', ''))
                    elif sort_by == "Operation":
                        filtered_images.sort(key=lambda x: x.get('operation', ''))
                    
                    # Display images
                    for idx, image_req in enumerate(filtered_images):
                        st.divider()
                        
                        col1, col2, col3, col4 = st.columns([3, 1, 1, 2])
                        
                        with col1:
                            # Request info
                            request_id = image_req.get('request_id', 'Unknown')
                            operation = image_req.get('operation', 'unknown')
                            editing_intent = image_req.get('editing_intent', 'unknown')
                            
                            st.markdown(f"**Request {idx+1}:** `{request_id[:12]}...`")
                            st.write(f"**Operation:** {operation.title()} ({editing_intent})")
                            st.write(f"**Created:** {image_req.get('created_at', 'Unknown')}")
                            
                            # Show prompt
                            if image_req.get('prompt'):
                                with st.expander("📝 View Prompt", expanded=False):
                                    st.write(image_req['prompt'])
                            
                            # Show description if available
                            if image_req.get('description'):
                                st.write(f"**AI Description:** {image_req['description']}")
                        
                        with col2:
                            status_icons = {
                                'completed': '🟢',
                                'failed': '🔴', 
                                'processing': '🟡'
                            }
                            status = image_req.get('status', 'unknown')
                            st.write(f"{status_icons.get(status, '⚪')} {status.title()}")
                        
                        with col3:
                            num_images = len(image_req.get('output_image_urls', []))
                            st.write(f"**{num_images} images**")
                            if image_req.get('operation') == 'edit':
                                num_inputs = len(image_req.get('input_image_urls', []))
                                st.write(f"From {num_inputs} inputs")
                        
                        with col4:
                            if image_req.get('status') == 'completed' and image_req.get('output_image_urls'):
                                # Show images
                                with st.expander(f"🖼️ View Images ({len(image_req['output_image_urls'])})", expanded=False):
                                    for img_idx, img_url in enumerate(image_req['output_image_urls']):
                                        try:
                                            st.image(img_url, caption=f"Image {img_idx+1}", width=300)
                                            
                                            # Download link
                                            st.markdown(f"[📥 Download Image {img_idx+1}]({img_url})")
                                        except Exception as e:
                                            st.error(f"Error displaying image {img_idx+1}: {e}")
                                            st.write(f"URL: {img_url}")
                                
                                # Show local files if available
                                local_paths = image_req.get('local_image_paths', [])
                                if local_paths:
                                    st.success(f"💾 {len(local_paths)} files saved locally")
                                else:
                                    if st.button(f"💾 Save Locally", key=f"save_img_{idx}"):
                                        try:
                                            downloaded_paths = st.session_state.agent.session_manager.download_and_store_images(
                                                request_id=image_req['request_id'],
                                                image_urls=image_req['output_image_urls']
                                            )
                                            if downloaded_paths:
                                                st.success(f"✅ Saved {len(downloaded_paths)} images!")
                                                st.rerun()
                                            else:
                                                st.error("❌ Failed to save images")
                                        except Exception as e:
                                            st.error(f"Error saving: {e}")
                            
                            elif image_req.get('status') == 'failed':
                                st.error(f"❌ Failed: {image_req.get('error_message', 'Unknown error')}")
                            
                            elif image_req.get('status') in ['processing', 'submitted']:
                                st.info("⏳ Processing...")
                
                else:
                    st.info("No images in library yet.")
            
            else:
                st.info("No image data available.")
        
        else:
            st.warning("Image library requires user session.")
    
    except Exception as e:
        st.error(f"Error loading image library: {e}")


def show_media_analytics():
    """Show analytics for both videos and images."""
    st.markdown("#### 📊 Media Analytics")
    
    try:
        if st.session_state.agent.user_session:
            session_data = st.session_state.agent.session_manager.get_user_session_summary(
                st.session_state.agent.user_id
            )
            
            if session_data:
                video_requests = session_data.get('video_requests', [])
                image_requests = session_data.get('image_requests', [])
                
                # Overall stats
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Total Videos", len(video_requests))
                    completed_videos = len([v for v in video_requests if v.get('status') == 'completed'])
                    st.metric("Completed Videos", completed_videos)
                
                with col2:
                    st.metric("Total Image Requests", len(image_requests))
                    completed_images = len([img for img in image_requests if img.get('status') == 'completed'])
                    st.metric("Completed Images", completed_images)
                
                with col3:
                    total_images_generated = sum(len(img.get('output_image_urls', [])) for img in image_requests)
                    st.metric("Images Generated", total_images_generated)
                    
                    edit_operations = len([img for img in image_requests if img.get('operation') == 'edit'])
                    create_operations = len([img for img in image_requests if img.get('operation') == 'create'])
                    st.write(f"**Edits:** {edit_operations} | **Creations:** {create_operations}")
                
                with col4:
                    # Calculate total duration for videos
                    total_duration = sum(v.get('duration', 8) for v in video_requests)
                    st.metric("Total Video Duration", f"{total_duration}s")
                    
                    # Audio enabled videos
                    audio_videos = len([v for v in video_requests if v.get('generate_audio', True)])
                    st.write(f"**With Audio:** {audio_videos}/{len(video_requests)}")
                
                # Charts and detailed analysis
                st.divider()
                
                tab1, tab2, tab3 = st.tabs(["📈 Trends", "🎯 Content Types", "💡 Insights"])
                
                with tab1:
                    # Timeline analysis
                    st.markdown("##### 📅 Creation Timeline")
                    
                    # Combine video and image requests for timeline
                    all_requests = []
                    for v in video_requests:
                        all_requests.append({
                            'date': v.get('created_at', ''),
                            'type': 'Video',
                            'status': v.get('status', 'unknown')
                        })
                    for img in image_requests:
                        all_requests.append({
                            'date': img.get('created_at', ''),
                            'type': 'Image',
                            'status': img.get('status', 'unknown')
                        })
                    
                    if all_requests:
                        # Group by date
                        from collections import defaultdict
                        daily_counts = defaultdict(lambda: {'Video': 0, 'Image': 0})
                        
                        for req in all_requests:
                            if req['date'] and req['status'] == 'completed':
                                # Extract date part
                                date_part = req['date'][:10] if len(req['date']) >= 10 else req['date']
                                daily_counts[date_part][req['type']] += 1
                        
                        if daily_counts:
                            st.write("**Daily Completion Counts:**")
                            for date, counts in sorted(daily_counts.items()):
                                st.write(f"📅 {date}: {counts['Video']} videos, {counts['Image']} images")
                
                with tab2:
                    # Content type analysis
                    st.markdown("##### 🎯 Content Analysis")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("**Video Types:**")
                        video_types = {}
                        for v in video_requests:
                            vtype = v.get('video_type', 'text-to-video')
                            video_types[vtype] = video_types.get(vtype, 0) + 1
                        
                        for vtype, count in video_types.items():
                            st.write(f"• {vtype}: {count}")
                    
                    with col2:
                        st.markdown("**Image Operations:**")
                        operation_counts = {}
                        intent_counts = {}
                        
                        for img in image_requests:
                            op = img.get('operation', 'unknown')
                            intent = img.get('editing_intent', 'unknown')
                            
                            operation_counts[op] = operation_counts.get(op, 0) + 1
                            intent_counts[intent] = intent_counts.get(intent, 0) + 1
                        
                        for op, count in operation_counts.items():
                            st.write(f"• {op}: {count}")
                        
                        st.markdown("**Editing Intents:**")
                        for intent, count in intent_counts.items():
                            st.write(f"• {intent}: {count}")
                
                with tab3:
                    # Insights and recommendations
                    st.markdown("##### 💡 Insights & Recommendations")
                    
                    # Success rate analysis
                    video_success_rate = (completed_videos / len(video_requests) * 100) if video_requests else 0
                    image_success_rate = (completed_images / len(image_requests) * 100) if image_requests else 0
                    
                    st.write(f"**Success Rates:**")
                    st.write(f"• Videos: {video_success_rate:.1f}% ({completed_videos}/{len(video_requests)})")
                    st.write(f"• Images: {image_success_rate:.1f}% ({completed_images}/{len(image_requests)})")
                    
                    # Recommendations
                    st.markdown("**💡 Recommendations:**")
                    if video_success_rate < 80:
                        st.warning("Consider reviewing video prompts - success rate could be improved")
                    if image_success_rate < 80:
                        st.warning("Consider reviewing image prompts - success rate could be improved")
                    
                    if total_images_generated > completed_videos * 2:
                        st.info("💡 You're generating many images - consider using them for image-to-video!")
                    
                    if len(image_requests) == 0:
                        st.info("💡 Try the image editing features to enhance your creative workflow!")
                    
                    if audio_videos < len(video_requests) * 0.5:
                        st.info("💡 Consider enabling audio for more engaging videos!")
            
            else:
                st.info("No analytics data available yet. Create some content to see insights!")
        
        else:
            st.warning("Analytics require user session.")
    
    except Exception as e:
        st.error(f"Error loading analytics: {e}")


if __name__ == "__main__":
    main()