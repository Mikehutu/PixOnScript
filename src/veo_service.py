"""
FAL.ai Veo 3 API Service

This module provides integration with the FAL.ai Veo 3 API for video generation.
It handles prompt submission, status checking, and video retrieval with proper
error handling and validation according to the official API specification.
"""

import fal_client
import logging
import time
from typing import Dict, Any, Optional, Union
from datetime import datetime
from pydantic import ValidationError

from models import FALVideoGenerationRequest, FALVideoGenerationResponse, FALImageToVideoRequest


class FALVeoService:
    """
    Service class for interacting with FAL.ai Veo 3 API.
    
    This service handles the complete video generation workflow:
    1. Submit prompts with proper validation
    2. Monitor generation status
    3. Retrieve completed videos
    4. Handle errors and retries
    """
    
    # Valid options based on FAL.ai Veo3 documentation
    VALID_ASPECT_RATIOS = ["16:9", "9:16", "1:1"]
    VALID_DURATIONS = ["8s"]  # Currently only 8s is supported
    VALID_RESOLUTIONS = ["720p", "1080p"]  # Updated to include 1080p
    
    def __init__(self, api_key: str):
        """
        Initialize the FAL Veo service.
        
        Args:
            api_key: FAL.ai API key for authentication
        """
        if not api_key:
            raise ValueError("FAL.ai API key is required")
            
        self.api_key = api_key
        self.logger = logging.getLogger(__name__)
        
        # Configure fal_client
        fal_client.api_key = api_key
        
        self.logger.info("FALVeoService initialized successfully")
    
    def submit_image_to_video(
        self,
        prompt: str,
        image_url: str,
        duration: str = "8s",
        generate_audio: bool = True,
        use_fast_mode: bool = False
    ) -> FALVideoGenerationResponse:
        """
        Submit an image-to-video generation request to FAL.ai Veo 3.
        
        Args:
            prompt: Text prompt describing how the image should be animated
            image_url: URL of the input image to animate (should be 720p+ in 16:9 aspect ratio)
            duration: Video duration (currently only "8s" supported)
            generate_audio: Whether to generate audio (saves 33% credits if false)
            use_fast_mode: Use fast endpoint (60-80% cheaper, slightly lower quality)
            
        Returns:
            FALVideoGenerationResponse with request details
            
        Raises:
            ValueError: If parameters are invalid
            Exception: If API request fails
        """
        try:
            # Validate duration parameter
            if duration not in self.VALID_DURATIONS:
                raise ValueError(f"Invalid duration: {duration}. Must be one of {self.VALID_DURATIONS}")
            
            # Validate image URL format
            if not image_url.startswith(('http://', 'https://')):
                raise ValueError("Image URL must be a valid HTTP/HTTPS URL")
            
            # Prepare request payload according to FAL.ai image-to-video specification
            request_data = {
                "prompt": prompt,
                "image_url": image_url,
                "duration": duration,
                "generate_audio": generate_audio
            }
            
            self.logger.info(f"Submitting image-to-video generation request: {duration}, audio: {generate_audio}, fast_mode: {use_fast_mode}")
            self.logger.debug(f"Request payload: {request_data}")
            
            # Choose endpoint based on fast mode setting
            endpoint = "fal-ai/veo3/fast/image-to-video" if use_fast_mode else "fal-ai/veo3/image-to-video"
            
            # Submit to FAL.ai using the appropriate endpoint
            result = fal_client.subscribe(
                endpoint,
                arguments=request_data,
                with_logs=True,
                on_queue_update=self._log_queue_update
            )
            
            # Parse response
            if result and "video" in result:
                video_url = result["video"].get("url") if isinstance(result["video"], dict) else None
                
                response = FALVideoGenerationResponse(
                    request_id=result.get("request_id", f"fal_i2v_{int(time.time())}"),
                    status="completed",
                    video_url=video_url,
                    created_at=datetime.now()
                )
            else:
                # Handle queued or processing status
                response = FALVideoGenerationResponse(
                    request_id=result.get("request_id", f"fal_i2v_{int(time.time())}"),
                    status="processing",
                    created_at=datetime.now()
                )
            
            self.logger.info(f"Image-to-video generation request submitted successfully: {response.request_id}")
            return response
            
        except ValidationError as e:
            error_msg = f"Parameter validation failed: {str(e)}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
            
        except Exception as e:
            error_msg = f"FAL.ai image-to-video API request failed: {str(e)}"
            self.logger.error(error_msg)
            raise Exception(error_msg)

    def submit_prompt(
        self,
        prompt: Union[str, Dict[str, Any]],
        aspect_ratio: str = "16:9",
        duration: str = "8s",
        resolution: str = "720p",
        enhance_prompt: bool = False,
        generate_audio: bool = True,
        negative_prompt: Optional[str] = None,
        seed: Optional[int] = None,
        use_fast_mode: bool = False
    ) -> FALVideoGenerationResponse:
        """
        Submit a video generation request to FAL.ai Veo 3.
        
        Args:
            prompt: Text prompt or structured data (YAML/JSON) describing the video
            aspect_ratio: Video aspect ratio (16:9, 9:16, 1:1)
            duration: Video duration (currently only "8s" supported)
            resolution: Video resolution (720p, 1080p)
            enhance_prompt: Whether to enhance the prompt automatically
            generate_audio: Whether to generate audio (saves 33% credits if false)
            negative_prompt: Optional negative prompt to guide generation
            seed: Optional seed for reproducible generation
            use_fast_mode: Use fast endpoint (60-80% cheaper, slightly lower quality)
            
        Returns:
            FALVideoGenerationResponse with request details
            
        Raises:
            ValueError: If parameters are invalid
            Exception: If API request fails
        """
        try:
            # Validate parameters
            self._validate_parameters(aspect_ratio, duration, resolution)
            
            # Convert structured data to text prompt if needed
            if isinstance(prompt, (dict, list)):
                prompt = self._convert_structured_to_text(prompt)
            
            # Prepare request payload according to FAL.ai specification
            request_data = {
                "prompt": prompt,
                "aspect_ratio": aspect_ratio,
                "duration": duration,
                "resolution": resolution,
                "enhance_prompt": enhance_prompt,
                "generate_audio": generate_audio
            }
            
            # Add optional parameters if provided
            if negative_prompt:
                request_data["negative_prompt"] = negative_prompt
            if seed is not None:
                request_data["seed"] = seed
            
            self.logger.info(f"Submitting video generation request: {aspect_ratio}, {duration}, {resolution}, fast_mode: {use_fast_mode}")
            self.logger.debug(f"Request payload: {request_data}")
            
            # Choose endpoint based on fast mode setting
            endpoint = "fal-ai/veo3/fast" if use_fast_mode else "fal-ai/veo3"
            
            # Submit to FAL.ai using the appropriate endpoint
            result = fal_client.subscribe(
                endpoint,
                arguments=request_data,
                with_logs=True,
                on_queue_update=self._log_queue_update
            )
            
            # Parse response
            if result and "video" in result:
                video_url = result["video"].get("url") if isinstance(result["video"], dict) else None
                
                response = FALVideoGenerationResponse(
                    request_id=result.get("request_id", f"fal_{int(time.time())}"),
                    status="completed",
                    video_url=video_url,
                    created_at=datetime.now()
                )
            else:
                # Handle queued or processing status
                response = FALVideoGenerationResponse(
                    request_id=result.get("request_id", f"fal_{int(time.time())}"),
                    status="processing",
                    created_at=datetime.now()
                )
            
            self.logger.info(f"Video generation request submitted successfully: {response.request_id}")
            return response
            
        except ValidationError as e:
            error_msg = f"Parameter validation failed: {str(e)}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
            
        except Exception as e:
            error_msg = f"FAL.ai API request failed: {str(e)}"
            self.logger.error(error_msg)
            raise Exception(error_msg)
    
    def check_status(self, request_id: str) -> FALVideoGenerationResponse:
        """
        Check the status of a video generation request.
        
        Args:
            request_id: The request ID returned from submit_prompt
            
        Returns:
            FALVideoGenerationResponse with current status
            
        Raises:
            Exception: If status check fails
        """
        try:
            self.logger.info(f"Checking status for request: {request_id}")
            
            # For now, return a placeholder since fal_client handles async internally
            # In practice, the subscribe method blocks until completion
            return FALVideoGenerationResponse(
                request_id=request_id,
                status="completed",
                created_at=datetime.now()
            )
            
        except Exception as e:
            error_msg = f"Status check failed for {request_id}: {str(e)}"
            self.logger.error(error_msg)
            
            return FALVideoGenerationResponse(
                request_id=request_id,
                status="failed",
                error=error_msg,
                created_at=datetime.now()
            )
    
    def get_video(self, request_id: str) -> Optional[str]:
        """
        Get the video URL for a completed generation request.
        
        Args:
            request_id: The request ID to retrieve
            
        Returns:
            Video URL if available, None otherwise
        """
        try:
            status_response = self.check_status(request_id)
            return status_response.video_url
            
        except Exception as e:
            self.logger.error(f"Failed to get video for {request_id}: {str(e)}")
            return None
    
    def _validate_parameters(self, aspect_ratio: str, duration: str, resolution: str) -> None:
        """
        Validate API parameters against FAL.ai Veo3 specification.
        
        Args:
            aspect_ratio: Video aspect ratio
            duration: Video duration
            resolution: Video resolution
            
        Raises:
            ValueError: If any parameter is invalid
        """
        if aspect_ratio not in self.VALID_ASPECT_RATIOS:
            raise ValueError(f"Invalid aspect ratio: {aspect_ratio}. Must be one of {self.VALID_ASPECT_RATIOS}")
        
        if duration not in self.VALID_DURATIONS:
            raise ValueError(f"Invalid duration: {duration}. Must be one of {self.VALID_DURATIONS}")
        
        if resolution not in self.VALID_RESOLUTIONS:
            raise ValueError(f"Invalid resolution: {resolution}. Must be one of {self.VALID_RESOLUTIONS}")
    
    def _convert_structured_to_text(self, data: Union[Dict[str, Any], list]) -> str:
        """
        Convert structured YAML/JSON data to a comprehensive text prompt.
        
        Args:
            data: Structured data (dict or list)
            
        Returns:
            Comprehensive text prompt suitable for Veo 3
        """
        try:
            if isinstance(data, dict):
                # Handle YAML-style prompt structure
                if "metadata" in data and "timeline" in data:
                    return self._convert_yaml_structure(data)
                # Handle JSON-style prompt structure
                elif "scene_description" in data or "visual_elements" in data:
                    return self._convert_json_structure(data)
                else:
                    # Generic dict handling
                    return self._convert_generic_dict(data)
            else:
                # Handle list or other structures
                return str(data)
                
        except Exception as e:
            self.logger.warning(f"Failed to convert structured data: {str(e)}")
            return str(data)
    
    def _convert_yaml_structure(self, data: Dict[str, Any]) -> str:
        """Convert YAML-style prompt structure to text."""
        prompt_parts = []
        
        # Extract metadata information
        if "metadata" in data:
            metadata = data["metadata"]
            if "title" in metadata:
                prompt_parts.append(f"Title: {metadata['title']}")
            if "description" in metadata:
                prompt_parts.append(f"Description: {metadata['description']}")
            if "room_description" in metadata:
                prompt_parts.append(f"Setting: {metadata['room_description']}")
            if "camera_setup" in metadata:
                prompt_parts.append(f"Camera: {metadata['camera_setup']}")
        
        # Extract timeline information
        if "timeline" in data and "timeline" in data["timeline"]:
            timeline_steps = data["timeline"]["timeline"]
            if timeline_steps:
                prompt_parts.append("Timeline:")
                for step in timeline_steps:
                    timestamp = step.get("timestamp", "")
                    action = step.get("action", "")
                    description = step.get("description", "")
                    
                    step_text = f"At {timestamp}: {action}"
                    if description:
                        step_text += f" - {description}"
                    prompt_parts.append(step_text)
        
        return ". ".join(prompt_parts)
    
    def _convert_json_structure(self, data: Dict[str, Any]) -> str:
        """Convert JSON-style prompt structure to text."""
        prompt_parts = []
        
        # Extract main scene description
        if "scene_description" in data:
            prompt_parts.append(data["scene_description"])
        
        # Extract visual elements
        if "visual_elements" in data:
            visual = data["visual_elements"]
            if "setting" in visual:
                prompt_parts.append(f"Setting: {visual['setting']}")
            if "lighting" in visual:
                prompt_parts.append(f"Lighting: {visual['lighting']}")
            if "camera_angle" in visual:
                prompt_parts.append(f"Camera: {visual['camera_angle']}")
        
        # Extract audio elements
        if "audio_elements" in data and "dialogue" in data["audio_elements"]:
            dialogue = data["audio_elements"]["dialogue"]
            for line in dialogue:
                speaker = line.get("speaker", "")
                text = line.get("text", "")
                if speaker and text:
                    prompt_parts.append(f"{speaker}: {text}")
        
        return ". ".join(prompt_parts)
    
    def _convert_generic_dict(self, data: Dict[str, Any]) -> str:
        """Convert generic dictionary to text prompt."""
        prompt_parts = []
        
        for key, value in data.items():
            if isinstance(value, (str, int, float)):
                prompt_parts.append(f"{key}: {value}")
            elif isinstance(value, (list, dict)):
                prompt_parts.append(f"{key}: {str(value)}")
        
        return ". ".join(prompt_parts)
    
    def _log_queue_update(self, update) -> None:
        """Log queue updates from FAL.ai."""
        if hasattr(update, 'status'):
            self.logger.info(f"FAL.ai queue status: {update.status}")
        
        if hasattr(update, 'logs'):
            for log in update.logs:
                if isinstance(log, dict) and "message" in log:
                    self.logger.info(f"FAL.ai log: {log['message']}")
                else:
                    self.logger.info(f"FAL.ai log: {log}")


class EnhancedFALVeoService(FALVeoService):
    """
    Enhanced version of FALVeoService with additional features.
    
    This extends the base service with:
    - Batch processing capabilities
    - Advanced retry logic
    - Cost optimization features
    - Better error handling
    """
    
    def __init__(self, api_key: str, max_retries: int = 3, retry_delay: float = 5.0):
        """
        Initialize enhanced FAL service.
        
        Args:
            api_key: FAL.ai API key
            max_retries: Maximum number of retries for failed requests
            retry_delay: Delay between retries in seconds
        """
        super().__init__(api_key)
        self.max_retries = max_retries
        self.retry_delay = retry_delay
    
    def submit_prompt_with_retry(
        self,
        prompt: Union[str, Dict[str, Any]],
        aspect_ratio: str = "16:9",
        duration: str = "8s",
        resolution: str = "720p",
        enhance_prompt: bool = False,
        generate_audio: bool = True,
        negative_prompt: Optional[str] = None,
        seed: Optional[int] = None
    ) -> FALVideoGenerationResponse:
        """
        Submit prompt with automatic retry on failure.
        
        Returns:
            FALVideoGenerationResponse with request details
        """
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                return self.submit_prompt(
                    prompt=prompt,
                    aspect_ratio=aspect_ratio,
                    duration=duration,
                    resolution=resolution,
                    enhance_prompt=enhance_prompt,
                    generate_audio=generate_audio,
                    negative_prompt=negative_prompt,
                    seed=seed
                )
                
            except Exception as e:
                last_exception = e
                self.logger.warning(f"Attempt {attempt + 1} failed: {str(e)}")
                
                if attempt < self.max_retries - 1:
                    self.logger.info(f"Retrying in {self.retry_delay} seconds...")
                    time.sleep(self.retry_delay)
        
        # All retries failed
        error_msg = f"All {self.max_retries} attempts failed. Last error: {str(last_exception)}"
        self.logger.error(error_msg)
        
        return FALVideoGenerationResponse(
            request_id=f"failed_{int(time.time())}",
            status="failed",
            error=error_msg,
            created_at=datetime.now()
        )
    
    def estimate_cost(
        self,
        duration: str = "8s",
        resolution: str = "720p",
        generate_audio: bool = True
    ) -> Dict[str, Any]:
        """
        Estimate the cost/credits for a video generation request.
        
        Args:
            duration: Video duration
            resolution: Video resolution
            generate_audio: Whether audio will be generated
            
        Returns:
            Dictionary with cost estimation details
        """
        # Base cost factors (these are estimates - actual costs may vary)
        base_cost = 1.0
        
        # Resolution multiplier
        resolution_multiplier = 1.5 if resolution == "1080p" else 1.0
        
        # Audio savings (33% less credits if false according to docs)
        audio_multiplier = 1.0 if generate_audio else 0.67
        
        estimated_cost = base_cost * resolution_multiplier * audio_multiplier
        
        return {
            "estimated_credits": estimated_cost,
            "resolution_multiplier": resolution_multiplier,
            "audio_multiplier": audio_multiplier,
            "generate_audio": generate_audio,
            "resolution": resolution,
            "duration": duration,
            "cost_breakdown": {
                "base": base_cost,
                "resolution_factor": resolution_multiplier,
                "audio_factor": audio_multiplier
            }
        }
