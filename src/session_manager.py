"""
Session Management Service for the Veo 3 Prompt-Generating Ad Agent.

This module handles user sessions, video generation history, and persistent state management.
It provides functionality for:
- Creating and managing user sessions
- Tracking video generation requests and status
- Storing video metadata and download links
- Maintaining session persistence across UI navigation and logout
- Providing session analytics and usage tracking

The session manager ensures users can track their video generation history
and resume work even after browser refresh or logout/login cycles.
"""

import os
import json
import uuid
import hashlib
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

from models import FALVideoGenerationResponse


@dataclass
class ImageRequest:
    """
    Represents a single image editing/generation request within a user session.
    
    Tracks the complete lifecycle of an image from initial request through completion,
    including metadata, status updates, and final image URLs.
    """
    request_id: str
    user_id: str
    session_id: str
    operation: str  # "edit" or "create"
    prompt: str  # The prompt sent to FAL.ai
    input_image_urls: List[str]  # Input images for editing (empty for creation)
    editing_intent: str  # enhance, transform, style, product, brand, cinematic
    status: str  # submitted, processing, completed, failed, cancelled
    created_at: datetime
    updated_at: datetime
    output_image_urls: List[str] = None  # URLs of generated/edited images
    local_image_paths: List[str] = None  # Paths to downloaded image files
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None  # Additional metadata
    description: Optional[str] = None  # Description from the AI model

    def __post_init__(self):
        """Initialize lists if they are None."""
        if self.output_image_urls is None:
            self.output_image_urls = []
        if self.local_image_paths is None:
            self.local_image_paths = []

    def to_dict(self) -> Dict[str, Any]:
        """Convert ImageRequest to dictionary for JSON serialization."""
        data = asdict(self)
        # Convert datetime objects to ISO strings
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ImageRequest':
        """Create ImageRequest from dictionary (for JSON deserialization)."""
        # Convert ISO strings back to datetime objects
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        return cls(**data)

    def update_status(self, status: str, output_image_urls: List[str] = None, 
                     error_message: Optional[str] = None, description: Optional[str] = None):
        """Update the request status and related fields."""
        self.status = status
        self.updated_at = datetime.now()
        if output_image_urls:
            self.output_image_urls = output_image_urls
        if error_message:
            self.error_message = error_message
        if description:
            self.description = description


@dataclass
class VideoRequest:
    """
    Represents a single video generation request within a user session.
    
    Tracks the complete lifecycle of a video from initial request through completion,
    including metadata, status updates, and final video URL.
    """
    request_id: str
    user_id: str
    session_id: str
    prompt: str  # The JSON or YAML prompt sent to FAL.ai
    prompt_format: str  # "JSON" or "YAML"
    description: str  # Original user description
    aspect_ratio: str
    duration: int
    status: str  # submitted, processing, completed, failed, cancelled
    created_at: datetime
    updated_at: datetime
    video_url: Optional[str] = None
    local_video_path: Optional[str] = None  # Path to downloaded video file
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None  # Additional metadata

    def to_dict(self) -> Dict[str, Any]:
        """Convert VideoRequest to dictionary for JSON serialization."""
        data = asdict(self)
        # Convert datetime objects to ISO strings
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VideoRequest':
        """Create VideoRequest from dictionary (for JSON deserialization)."""
        # Convert ISO strings back to datetime objects
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        return cls(**data)

    def update_status(self, status: str, video_url: Optional[str] = None, error_message: Optional[str] = None):
        """Update the request status and related fields."""
        self.status = status
        self.updated_at = datetime.now()
        if video_url:
            self.video_url = video_url
        if error_message:
            self.error_message = error_message


@dataclass
class UserSession:
    """
    Represents a user session containing multiple video and image requests and session metadata.
    
    Sessions persist across browser refreshes and login cycles, allowing users
    to maintain their generation history and resume work.
    """
    session_id: str
    user_id: str
    created_at: datetime
    last_active: datetime
    video_requests: List[VideoRequest]
    image_requests: List[ImageRequest]
    session_metadata: Dict[str, Any]  # User preferences, settings, etc.
    is_active: bool = True

    def __post_init__(self):
        """Initialize lists if they are None."""
        if self.image_requests is None:
            self.image_requests = []

    def to_dict(self) -> Dict[str, Any]:
        """Convert UserSession to dictionary for JSON serialization."""
        return {
            'session_id': self.session_id,
            'user_id': self.user_id,
            'created_at': self.created_at.isoformat(),
            'last_active': self.last_active.isoformat(),
            'video_requests': [req.to_dict() for req in self.video_requests],
            'image_requests': [req.to_dict() for req in self.image_requests],
            'session_metadata': self.session_metadata,
            'is_active': self.is_active
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserSession':
        """Create UserSession from dictionary (for JSON deserialization)."""
        return cls(
            session_id=data['session_id'],
            user_id=data['user_id'],
            created_at=datetime.fromisoformat(data['created_at']),
            last_active=datetime.fromisoformat(data['last_active']),
            video_requests=[VideoRequest.from_dict(req_data) for req_data in data['video_requests']],
            image_requests=[ImageRequest.from_dict(req_data) for req_data in data.get('image_requests', [])],
            session_metadata=data.get('session_metadata', {}),
            is_active=data.get('is_active', True)
        )

    def add_video_request(self, request: VideoRequest):
        """Add a new video request to this session."""
        self.video_requests.append(request)
        self.last_active = datetime.now()

    def add_image_request(self, request: ImageRequest):
        """Add a new image request to this session."""
        self.image_requests.append(request)
        self.last_active = datetime.now()

    def get_video_request(self, request_id: str) -> Optional[VideoRequest]:
        """Get a specific video request by ID."""
        for request in self.video_requests:
            if request.request_id == request_id:
                return request
        return None

    def get_image_request(self, request_id: str) -> Optional[ImageRequest]:
        """Get a specific image request by ID."""
        for request in self.image_requests:
            if request.request_id == request_id:
                return request
        return None

    def update_video_request(self, request_id: str, status: str, 
                           video_url: Optional[str] = None, 
                           error_message: Optional[str] = None) -> bool:
        """Update a video request's status."""
        request = self.get_video_request(request_id)
        if request:
            request.update_status(status, video_url, error_message)
            self.last_active = datetime.now()
            return True
        return False

    def update_image_request(self, request_id: str, status: str, 
                           output_image_urls: List[str] = None, 
                           error_message: Optional[str] = None,
                           description: Optional[str] = None) -> bool:
        """Update an image request's status."""
        request = self.get_image_request(request_id)
        if request:
            request.update_status(status, output_image_urls, error_message, description)
            self.last_active = datetime.now()
            return True
        return False

    def get_active_requests(self) -> List[VideoRequest]:
        """Get all video requests that are still processing."""
        return [req for req in self.video_requests 
                if req.status in ['submitted', 'processing', 'in_progress']]

    def get_active_image_requests(self) -> List[ImageRequest]:
        """Get all image requests that are still processing."""
        return [req for req in self.image_requests 
                if req.status in ['submitted', 'processing', 'in_progress']]

    def get_completed_requests(self) -> List[VideoRequest]:
        """Get all completed video requests."""
        return [req for req in self.video_requests if req.status == 'completed']

    def get_completed_image_requests(self) -> List[ImageRequest]:
        """Get all completed image requests."""
        return [req for req in self.image_requests if req.status == 'completed']

    def get_failed_requests(self) -> List[VideoRequest]:
        """Get all failed video requests."""
        return [req for req in self.video_requests if req.status == 'failed']


class SessionManager:
    """
    Main session management service for handling user sessions and video tracking.
    
    This service provides:
    - User session creation and management
    - Video request tracking across sessions
    - Persistent storage of session data
    - Session analytics and reporting
    - Video download and local storage management
    """

    def __init__(self, storage_dir: str = "data/sessions", videos_dir: str = "data/videos/completed"):
        """
        Initialize the SessionManager.
        
        Args:
            storage_dir: Directory to store session data files
            videos_dir: Directory to store downloaded video files
        """
        self.storage_dir = Path(storage_dir)
        self.videos_dir = Path(videos_dir)
        
        # Create directories if they don't exist
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        
        # In-memory cache of active sessions
        self.active_sessions: Dict[str, UserSession] = {}
        
        # Load existing sessions from storage
        self._load_existing_sessions()
    
    def create_user_session(self, user_id: str) -> UserSession:
        """
        Create a new user session.
        
        Args:
            user_id: Unique identifier for the user
            
        Returns:
            UserSession: New session object
        """
        session_id = str(uuid.uuid4())
        session = UserSession(
            session_id=session_id,
            user_id=user_id,
            created_at=datetime.now(),
            last_active=datetime.now(),
            video_requests=[],
            session_metadata={
                'user_preferences': {},
                'total_videos_generated': 0,
                'total_duration_generated': 0
            }
        )
        
        # Store in memory and persist to disk
        self.active_sessions[session_id] = session
        self._save_session(session)
        
        self.logger.info(f"Created new session {session_id} for user {user_id}")
        return session
    
    def get_user_sessions(self, user_id: str) -> List[UserSession]:
        """
        Get all sessions for a specific user.
        
        Args:
            user_id: User identifier
            
        Returns:
            List of UserSession objects for the user
        """
        user_sessions = []
        
        # Check active sessions first
        for session in self.active_sessions.values():
            if session.user_id == user_id:
                user_sessions.append(session)
        
        # Load from disk if not in memory
        for session_file in self.storage_dir.glob(f"session_*_{user_id}.json"):
            session_id = session_file.stem.split('_')[1]
            if session_id not in self.active_sessions:
                session = self._load_session_from_file(session_file)
                if session:
                    user_sessions.append(session)
                    self.active_sessions[session_id] = session
        
        # Sort by last active (most recent first)
        user_sessions.sort(key=lambda s: s.last_active, reverse=True)
        return user_sessions
    
    def get_active_session(self, user_id: str) -> Optional[UserSession]:
        """
        Get the most recent active session for a user.
        
        Args:
            user_id: User identifier
            
        Returns:
            Most recent UserSession or None if no active sessions
        """
        user_sessions = self.get_user_sessions(user_id)
        if user_sessions:
            # Return the most recently active session
            return user_sessions[0]
        return None
    
    def get_session(self, session_id: str) -> Optional[UserSession]:
        """
        Get a specific session by ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            UserSession or None if not found
        """
        # Check memory cache first
        if session_id in self.active_sessions:
            return self.active_sessions[session_id]
        
        # Try to load from disk
        session_files = list(self.storage_dir.glob(f"session_{session_id}_*.json"))
        if session_files:
            session = self._load_session_from_file(session_files[0])
            if session:
                self.active_sessions[session_id] = session
            return session
        
        return None
    
    def add_video_request(self, session_id: str, prompt: str, prompt_format: str,
                         description: str, aspect_ratio: str, duration: int,
                         fal_response: FALVideoGenerationResponse) -> VideoRequest:
        """
        Add a new video generation request to a session.
        
        Args:
            session_id: Session identifier
            prompt: The JSON/YAML prompt sent to FAL.ai
            prompt_format: "JSON" or "YAML"
            description: Original user description
            aspect_ratio: Video aspect ratio
            duration: Video duration in seconds
            fal_response: Response from FAL.ai API
            
        Returns:
            VideoRequest: Created video request object
        """
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        video_request = VideoRequest(
            request_id=fal_response.request_id,
            user_id=session.user_id,
            session_id=session_id,
            prompt=prompt,
            prompt_format=prompt_format,
            description=description,
            aspect_ratio=aspect_ratio,
            duration=duration,
            status=fal_response.status,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            video_url=fal_response.video_url,
            error_message=fal_response.error,
            metadata={
                'original_prompt_length': len(prompt),
                'estimated_generation_time': duration * 30  # Rough estimate
            }
        )
        
        session.add_video_request(video_request)
        self._save_session(session)
        
        self.logger.info(f"Added video request {video_request.request_id} to session {session_id}")
        return video_request
    
    def update_video_status(self, request_id: str, status: str,
                          video_url: Optional[str] = None,
                          error_message: Optional[str] = None) -> bool:
        """
        Update the status of a video generation request.
        
        Args:
            request_id: Video request identifier
            status: New status (submitted, processing, completed, failed, etc.)
            video_url: Video URL if completed
            error_message: Error message if failed
            
        Returns:
            bool: True if update successful, False if request not found
        """
        # Find the session containing this request
        for session in self.active_sessions.values():
            if session.update_video_request(request_id, status, video_url, error_message):
                self._save_session(session)
                self.logger.info(f"Updated video request {request_id} status to {status}")
                return True
        
        # If not in memory, search disk storage
        for session_file in self.storage_dir.glob("session_*.json"):
            session = self._load_session_from_file(session_file)
            if session and session.update_video_request(request_id, status, video_url, error_message):
                self.active_sessions[session.session_id] = session
                self._save_session(session)
                self.logger.info(f"Updated video request {request_id} status to {status}")
                return True
        
        self.logger.warning(f"Video request {request_id} not found for status update")
        return False
    
    def get_video_request(self, request_id: str) -> Optional[VideoRequest]:
        """
        Get a specific video request by ID.
        
        Args:
            request_id: Video request identifier
            
        Returns:
            VideoRequest or None if not found
        """
        # Search active sessions first
        for session in self.active_sessions.values():
            request = session.get_video_request(request_id)
            if request:
                return request
        
        # Search disk storage
        for session_file in self.storage_dir.glob("session_*.json"):
            session = self._load_session_from_file(session_file)
            if session:
                request = session.get_video_request(request_id)
                if request:
                    # Load session into memory for future access
                    self.active_sessions[session.session_id] = session
                    return request
        
        return None
    
    def download_and_store_video(self, request_id: str, video_url: str) -> Optional[str]:
        """
        Download a completed video and store it locally.
        
        Args:
            request_id: Video request identifier
            video_url: URL of the completed video
            
        Returns:
            str: Local file path of downloaded video, or None if failed
        """
        try:
            import requests
            
            # Get the video request to access metadata
            video_request = self.get_video_request(request_id)
            if not video_request:
                self.logger.error(f"Video request {request_id} not found")
                return None
            
            # Generate local filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            user_id_short = video_request.user_id[:8]  # First 8 chars of user ID
            filename = f"{timestamp}_{user_id_short}_{request_id[:8]}.mp4"
            local_path = self.videos_dir / filename
            
            # Download the video
            self.logger.info(f"Downloading video from {video_url}")
            response = requests.get(video_url, timeout=300)  # 5 minute timeout
            response.raise_for_status()
            
            # Save to local file
            with open(local_path, 'wb') as f:
                f.write(response.content)
            
            # Update the video request with local path
            video_request.local_video_path = str(local_path)
            
            # Save the updated session
            session = self.get_session(video_request.session_id)
            if session:
                self._save_session(session)
            
            self.logger.info(f"Video {request_id} downloaded to {local_path}")
            return str(local_path)
            
        except Exception as e:
            self.logger.error(f"Failed to download video {request_id}: {str(e)}")
            return None

    def add_image_request(self, session_id: str, operation: str, prompt: str, 
                         input_image_urls: List[str], editing_intent: str,
                         request_id: str, status: str = "submitted") -> ImageRequest:
        """
        Add a new image editing/generation request to a session.
        
        Args:
            session_id: Session identifier
            operation: Type of operation ("edit" or "create")
            prompt: The prompt sent to FAL.ai
            input_image_urls: List of input image URLs (empty for creation)
            editing_intent: Intent of the editing (enhance, transform, style, etc.)
            request_id: Unique request identifier from FAL.ai
            status: Initial status of the request
            
        Returns:
            ImageRequest: Created image request object
        """
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        image_request = ImageRequest(
            request_id=request_id,
            user_id=session.user_id,
            session_id=session_id,
            operation=operation,
            prompt=prompt,
            input_image_urls=input_image_urls,
            editing_intent=editing_intent,
            status=status,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            metadata={
                'original_prompt_length': len(prompt),
                'num_input_images': len(input_image_urls)
            }
        )
        
        session.add_image_request(image_request)
        self._save_session(session)
        
        self.logger.info(f"Added image request {image_request.request_id} to session {session_id}")
        return image_request

    def update_image_status(self, request_id: str, status: str,
                          output_image_urls: List[str] = None,
                          error_message: Optional[str] = None,
                          description: Optional[str] = None) -> bool:
        """
        Update the status of an image editing/generation request.
        
        Args:
            request_id: Image request identifier
            status: New status ('processing', 'completed', 'failed')
            output_image_urls: List of output image URLs
            error_message: Error message if failed
            description: Description from the AI model
            
        Returns:
            bool: True if update successful, False otherwise
        """
        # Search through all sessions to find the request
        for session in self.active_sessions.values():
            if session.update_image_request(request_id, status, output_image_urls, error_message, description):
                self._save_session(session)
                self.logger.info(f"Updated image request {request_id} status to {status}")
                return True
        
        # If not in active sessions, load from storage
        all_sessions = self.load_all_sessions()
        for session in all_sessions:
            if session.update_image_request(request_id, status, output_image_urls, error_message, description):
                self._save_session(session)
                # Also update in active sessions if present
                if session.session_id in self.active_sessions:
                    self.active_sessions[session.session_id] = session
                self.logger.info(f"Updated image request {request_id} status to {status}")
                return True
        
        self.logger.warning(f"Image request {request_id} not found for status update")
        return False

    def get_image_request(self, request_id: str) -> Optional[ImageRequest]:
        """
        Get an image request by its ID.
        
        Args:
            request_id: Image request identifier
            
        Returns:
            ImageRequest object if found, None otherwise
        """
        # Check active sessions first
        for session in self.active_sessions.values():
            request = session.get_image_request(request_id)
            if request:
                return request
        
        # If not found, search all sessions
        all_sessions = self.load_all_sessions()
        for session in all_sessions:
            request = session.get_image_request(request_id)
            if request:
                # Add session to active cache
                if session.session_id not in self.active_sessions:
                    self.active_sessions[session.session_id] = session
                    return request
        
        return None

    def download_and_store_images(self, request_id: str, image_urls: List[str]) -> List[str]:
        """
        Download completed images and store them locally.
        
        Args:
            request_id: Image request identifier
            image_urls: List of URLs of the completed images
            
        Returns:
            List[str]: Local file paths of downloaded images
        """
        try:
            import requests
            from pathlib import Path
            
            # Get the image request to access metadata
            image_request = self.get_image_request(request_id)
            if not image_request:
                self.logger.error(f"Image request {request_id} not found")
                return []
            
            # Create images storage directory
            images_dir = Path("data/images/completed")
            images_dir.mkdir(parents=True, exist_ok=True)
            
            local_paths = []
            
            for i, image_url in enumerate(image_urls):
                try:
                    # Generate local filename
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    user_id_short = image_request.user_id[:8]  # First 8 chars of user ID
                    filename = f"{timestamp}_{user_id_short}_{request_id[:8]}_{i}.jpg"
                    local_path = images_dir / filename
                    
                    # Download the image
                    self.logger.info(f"Downloading image from {image_url}")
                    response = requests.get(image_url, timeout=60)  # 1 minute timeout
                    response.raise_for_status()
                    
                    # Save to local file
                    with open(local_path, 'wb') as f:
                        f.write(response.content)
                    
                    local_paths.append(str(local_path))
                    self.logger.info(f"Image {i} from request {request_id} downloaded to {local_path}")
                    
                except Exception as e:
                    self.logger.error(f"Failed to download image {i} from {image_url}: {str(e)}")
                    continue
            
            # Update the image request with local paths
            if local_paths:
                image_request.local_image_paths = local_paths
                
                # Save the updated session
                session = self.get_session(image_request.session_id)
                if session:
                    self._save_session(session)
            
            return local_paths
            
        except Exception as e:
            self.logger.error(f"Failed to download images for request {request_id}: {str(e)}")
            return []
    
    def get_user_analytics(self, user_id: str) -> Dict[str, Any]:
        """
        Get analytics and statistics for a user.
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary containing user analytics
        """
        user_sessions = self.get_user_sessions(user_id)
        
        total_videos = 0
        total_duration = 0
        videos_completed = 0
        videos_failed = 0
        videos_processing = 0
        
        earliest_session = None
        latest_activity = None
        
        for session in user_sessions:
            if not earliest_session or session.created_at < earliest_session:
                earliest_session = session.created_at
            
            if not latest_activity or session.last_active > latest_activity:
                latest_activity = session.last_active
            
            for request in session.video_requests:
                total_videos += 1
                total_duration += request.duration
                
                if request.status == 'completed':
                    videos_completed += 1
                elif request.status == 'failed':
                    videos_failed += 1
                elif request.status in ['submitted', 'processing', 'in_progress']:
                    videos_processing += 1
        
        return {
            'user_id': user_id,
            'total_sessions': len(user_sessions),
            'total_videos_requested': total_videos,
            'total_video_duration': total_duration,
            'videos_completed': videos_completed,
            'videos_failed': videos_failed,
            'videos_processing': videos_processing,
            'success_rate': videos_completed / total_videos if total_videos > 0 else 0,
            'earliest_session': earliest_session.isoformat() if earliest_session else None,
            'latest_activity': latest_activity.isoformat() if latest_activity else None,
            'average_video_duration': total_duration / total_videos if total_videos > 0 else 0
        }
    
    def get_user_session_summary(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a summary of user session data including all video and image requests.
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary containing session summary with video and image requests lists
        """
        try:
            user_sessions = self.get_user_sessions(user_id)
            
            if not user_sessions:
                return None
            
            # Combine all video requests from all sessions
            all_video_requests = []
            all_image_requests = []
            
            for session in user_sessions:
                # Process video requests
                for request in session.video_requests:
                    request_dict = request.to_dict()
                    # Ensure datetime objects are serializable
                    if 'created_at' in request_dict and hasattr(request_dict['created_at'], 'isoformat'):
                        request_dict['created_at'] = request_dict['created_at'].isoformat()
                    if 'updated_at' in request_dict and hasattr(request_dict['updated_at'], 'isoformat'):
                        request_dict['updated_at'] = request_dict['updated_at'].isoformat()
                    
                    # Add additional metadata if available
                    if hasattr(request, 'metadata'):
                        request_dict['metadata'] = request.metadata
                    if hasattr(request, 'resolution'):
                        request_dict['resolution'] = request.resolution
                    if hasattr(request, 'generate_audio'):
                        request_dict['generate_audio'] = request.generate_audio
                        
                    all_video_requests.append(request_dict)
                
                # Process image requests
                for request in session.image_requests:
                    request_dict = request.to_dict()
                    # Ensure datetime objects are serializable
                    if 'created_at' in request_dict and hasattr(request_dict['created_at'], 'isoformat'):
                        request_dict['created_at'] = request_dict['created_at'].isoformat()
                    if 'updated_at' in request_dict and hasattr(request_dict['updated_at'], 'isoformat'):
                        request_dict['updated_at'] = request_dict['updated_at'].isoformat()
                        
                    all_image_requests.append(request_dict)
            
            # Get most recent session for general info
            latest_session = max(user_sessions, key=lambda s: s.last_active)
            
            return {
                'user_id': user_id,
                'session_id': latest_session.session_id,
                'total_sessions': len(user_sessions),
                'video_requests': all_video_requests,
                'image_requests': all_image_requests,  # Add image requests to summary
                'last_active': latest_session.last_active.isoformat() if hasattr(latest_session.last_active, 'isoformat') else str(latest_session.last_active),
                'created_at': latest_session.created_at.isoformat() if hasattr(latest_session.created_at, 'isoformat') else str(latest_session.created_at)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting user session summary for {user_id}: {e}")
            return None
    
    def cleanup_old_sessions(self, days_old: int = 30):
        """
        Clean up sessions older than specified days.
        
        Args:
            days_old: Number of days after which to consider sessions old
        """
        cutoff_date = datetime.now() - timedelta(days=days_old)
        
        # Clean up from memory
        sessions_to_remove = []
        for session_id, session in self.active_sessions.items():
            if session.last_active < cutoff_date:
                sessions_to_remove.append(session_id)
        
        for session_id in sessions_to_remove:
            del self.active_sessions[session_id]
        
        # Clean up from disk
        for session_file in self.storage_dir.glob("session_*.json"):
            try:
                session = self._load_session_from_file(session_file)
                if session and session.last_active < cutoff_date:
                    session_file.unlink()
                    self.logger.info(f"Cleaned up old session file: {session_file}")
            except Exception as e:
                self.logger.error(f"Error cleaning up session file {session_file}: {e}")
        
        self.logger.info(f"Cleaned up sessions older than {days_old} days")
    
    def load_all_sessions(self):
        """
        Reload all sessions from storage.
        
        This method provides a public interface for refreshing the in-memory session
        cache from disk storage. Useful for dashboard refresh operations.
        """
        try:
            # Clear current active sessions
            self.active_sessions.clear()
            
            # Reload all sessions from storage
            self._load_existing_sessions()
            
            self.logger.info(f"Successfully reloaded {len(self.active_sessions)} sessions")
        except Exception as e:
            self.logger.error(f"Error reloading all sessions: {e}")
            raise
    
    def _load_existing_sessions(self):
        """Load existing sessions from storage into memory."""
        try:
            for session_file in self.storage_dir.glob("session_*.json"):
                session = self._load_session_from_file(session_file)
                if session:
                    self.active_sessions[session.session_id] = session
            
            self.logger.info(f"Loaded {len(self.active_sessions)} existing sessions")
        except Exception as e:
            self.logger.error(f"Error loading existing sessions: {e}")
    
    def _load_session_from_file(self, session_file: Path) -> Optional[UserSession]:
        """Load a session from a JSON file."""
        try:
            with open(session_file, 'r') as f:
                data = json.load(f)
            return UserSession.from_dict(data)
        except Exception as e:
            self.logger.error(f"Error loading session from {session_file}: {e}")
            return None
    
    def _save_session(self, session: UserSession):
        """Save a session to disk."""
        try:
            session_file = self.storage_dir / f"session_{session.session_id}_{session.user_id}.json"
            session_dict = session.to_dict()
            
            # Log session save details for debugging
            self.logger.info(f"Saving session {session.session_id} with {len(session_dict.get('image_requests', []))} image requests")
            
            with open(session_file, 'w') as f:
                json.dump(session_dict, f, indent=2)
                
            self.logger.info(f"Session {session.session_id} saved successfully to {session_file}")
        except Exception as e:
            self.logger.error(f"Error saving session {session.session_id}: {e}")
            self.logger.exception("Full traceback:")
    
    def get_system_stats(self) -> Dict[str, Any]:
        """
        Get system-wide statistics.
        
        Returns:
            Dictionary containing system statistics
        """
        total_sessions = len(self.active_sessions)
        total_requests = 0
        total_completed = 0
        total_failed = 0
        total_processing = 0
        
        for session in self.active_sessions.values():
            for request in session.video_requests:
                total_requests += 1
                if request.status == 'completed':
                    total_completed += 1
                elif request.status == 'failed':
                    total_failed += 1
                elif request.status in ['submitted', 'processing', 'in_progress']:
                    total_processing += 1
        
        return {
            'total_active_sessions': total_sessions,
            'total_video_requests': total_requests,
            'total_completed_videos': total_completed,
            'total_failed_videos': total_failed,
            'total_processing_videos': total_processing,
            'system_success_rate': total_completed / total_requests if total_requests > 0 else 0,
            'storage_directory': str(self.storage_dir),
            'videos_directory': str(self.videos_dir)
        }


# Global session manager instance
_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """
    Get the global session manager instance.
    
    Returns:
        SessionManager: Global session manager
    """
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager


def create_user_id(username: str) -> str:
    """
    Create a consistent user ID from username.
    
    Args:
        username: Username string
        
    Returns:
        str: Consistent user ID
    """
    return hashlib.sha256(username.encode()).hexdigest()[:16]