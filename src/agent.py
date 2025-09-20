"""
PixONscript Agent - Creative AI Platform Orchestrator.

This is the main orchestrator that coordinates the execution of all AI tools
in the workflow. It manages the data flow from user input through:
- Image creation and editing (Nano Banana, Flux)
- Video generation from text (Veo 3)
- Image animation (Veo 3)
- Content management and workflow orchestration
"""

import os
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from tools import DataGatheringTool, MetadataGeneratorTool, TimelineCreatorTool, ImageToVideoGeneratorTool
from tools.json_prompt_generator import JSONPromptGeneratorTool
from tools.image_editing_tool import ImageEditingTool, ImageEditingToolInput, ImageEditingToolOutput
from models import (
    YAMLPromptSchema, JSONPromptSchema, DataGatheringInput, MetadataGeneratorInput, 
    TimelineCreatorInput, JSONPromptGeneratorInput, AppConfig, AudioModel
)
from veo_service import FALVeoService
from image_editing_service import FALImageEditingService
from llm_service import LLMService
from session_manager import SessionManager, get_session_manager, create_user_id


class PromptAgent:
    """
    Main orchestrator for PixONscript's Creative AI Platform workflows.
    
    The PromptAgent coordinates the execution of multiple AI tools:
    1. Image Editing/Creation (Nano Banana, Flux)
    2. Data Gathering for context and research
    3. Video Generation from Text (Veo 3)
    4. Image Animation (Veo 3)
    5. Content management and session handling
    
    It maintains state throughout workflows and provides comprehensive
    error handling and logging for all AI services.
    """
    
    def __init__(self, config: Optional[AppConfig] = None, user_id: Optional[str] = None):
        """
        Initialize the PromptAgent with configuration and optional user context.
        
        Args:
            config: Optional AppConfig object. If None, will load from environment.
            user_id: Optional user identifier for session management
        """
        # Load configuration
        self.config = config or self._load_config_from_env()
        
        # Setup logging
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Initialize session management
        self.session_manager = get_session_manager()
        self.user_id = user_id
        
        # Initialize tools
        self.llm_service = LLMService(self.config.openrouter_api_key, self.config.llm_model)
        self.data_gathering_tool = DataGatheringTool(self.config.brave_api_key)
        self.metadata_generator_tool = MetadataGeneratorTool(self.llm_service)
        self.timeline_creator_tool = TimelineCreatorTool(self.llm_service)
        self.json_prompt_generator_tool = JSONPromptGeneratorTool(self.llm_service)
        self.image_to_video_generator_tool = ImageToVideoGeneratorTool(self.llm_service)
        self.image_editing_tool = ImageEditingTool(self.config.fal_api_key)
        
        # Initialize FAL services
        self.fal_service = FALVeoService(self.config.fal_api_key)
        self.image_editing_service = FALImageEditingService(self.config.fal_api_key)
        
        # Workflow state (legacy compatibility)
        self.current_session = {
            "session_id": None,
            "start_time": None,
            "user_input": None,
            "gathered_data": None,
            "metadata": None,
            "timeline": None,
            "yaml_prompt": None,
            "json_prompt": None,
            "video_request": None,
            "status": "ready"
        }
        
        # Current user session (new session management)
        self.user_session = None
        if self.user_id:
            self.user_session = self.session_manager.get_active_session(self.user_id)
            if not self.user_session:
                self.user_session = self.session_manager.create_user_session(self.user_id)
        
        self.logger.info("PromptAgent initialized successfully")
    
    def start_new_session(self, session_id: Optional[str] = None) -> str:
        """
        Start a new workflow session.
        
        Args:
            session_id: Optional custom session ID
            
        Returns:
            str: Session ID for tracking
        """
        session_id = session_id or f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.current_session = {
            "session_id": session_id,
            "start_time": datetime.now(),
            "user_input": None,
            "gathered_data": None,
            "metadata": None,
            "timeline": None,
            "yaml_prompt": None,
            "json_prompt": None,
            "video_request": None,
            "status": "started"
        }
        
        self.logger.info(f"New session started: {session_id}")
        return session_id
    
    def generate_prompt(self, description: str, style_preferences: Optional[str] = None,
                       duration_seconds: int = 8, data_sources: List[str] = None) -> Dict[str, Any]:
        """
        Generate a complete YAML prompt from natural language description.
        
        This is the main workflow method that orchestrates all tools to create
        a complete YAML prompt ready for video generation.
        
        Args:
            description: Natural language description of the desired video
            style_preferences: Optional style preferences
            duration_seconds: Target video duration (1-8 seconds for Veo 3)
            data_sources: Optional list of data sources ("web", "upload")
            
        Returns:
            Dict containing the generated prompt and workflow results
        """
        try:
            if not self.current_session["session_id"]:
                self.start_new_session()
            
            self.current_session["user_input"] = {
                "description": description,
                "style_preferences": style_preferences,
                "duration_seconds": duration_seconds,
                "data_sources": data_sources or ["web"]
            }
            self.current_session["status"] = "generating"
            
            self.logger.info(f"Starting prompt generation workflow - Session: {self.current_session['session_id']} - Description: {description[:100]}")
            
            # Step 1: Data Gathering
            self.logger.info("Step 1: Data gathering")
            data_input = DataGatheringInput(
                query=description,
                sources=data_sources or ["web"],
                max_results=5
            )
            
            data_output = self.data_gathering_tool.execute(data_input)
            if not data_output.success:
                raise Exception(f"Data gathering failed: {data_output.error_message}")
            
            self.current_session["gathered_data"] = data_output
            
            # Step 2: Metadata Generation
            self.logger.info("Step 2: Metadata generation")
            metadata_input = MetadataGeneratorInput(
                description=description,
                style_preferences=style_preferences,
                gathered_data=data_output.dict()
            )
            
            metadata_output = self.metadata_generator_tool.execute(metadata_input)
            if not metadata_output.success:
                raise Exception(f"Metadata generation failed: {metadata_output.error_message}")
            
            self.current_session["metadata"] = metadata_output
            
            # Step 3: Timeline Creation
            self.logger.info("Step 3: Timeline creation")
            timeline_input = TimelineCreatorInput(
                description=description,
                metadata=metadata_output.metadata,
                duration_seconds=duration_seconds
            )
            
            timeline_output = self.timeline_creator_tool.execute(timeline_input)
            if not timeline_output.success:
                raise Exception(f"Timeline creation failed: {timeline_output.error_message}")
            
            self.current_session["timeline"] = timeline_output
            
            # Step 4: YAML Compilation
            self.logger.info("Step 4: YAML compilation")
            yaml_schema = YAMLPromptSchema(
                metadata=metadata_output.metadata,
                timeline=timeline_output.timeline
            )
            
            # Validate the schema
            if not yaml_schema.validate_timeline_sequence():
                raise Exception("Timeline sequence validation failed")
            
            yaml_prompt = yaml_schema.to_yaml()
            self.current_session["yaml_prompt"] = yaml_prompt
            self.current_session["status"] = "completed"
            
            self.logger.info(f"Prompt generation completed successfully - Session: {self.current_session['session_id']}")
            
            return {
                "success": True,
                "session_id": self.current_session["session_id"],
                "yaml_prompt": yaml_prompt,
                "metadata": metadata_output.metadata.dict(),
                "timeline": [step.dict() for step in timeline_output.timeline],
                "gathered_data_summary": {
                    "sources_count": len(data_output.gathered_data),
                    "key_elements": data_output.key_elements,
                    "assembled_elements": data_output.assembled_elements
                }
            }
            
        except Exception as e:
            self.current_session["status"] = "error"
            self.logger.error(f"Prompt generation failed - Session: {self.current_session.get('session_id')} - Error: {str(e)}")
            
            return {
                "success": False,
                "error": str(e),
                "session_id": self.current_session.get("session_id"),
                "partial_results": self._get_partial_results()
            }
    
    def generate_json_prompt(self, description: str, style_preferences: Optional[str] = None,
                            duration_seconds: int = 8, data_sources: List[str] = None,
                            brand_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate a complete JSON prompt from natural language description.
        
        This method uses the new JSONPromptGeneratorTool to create optimized
        JSON prompts that provide better video generation results.
        
        Args:
            description: Natural language description of the desired video
            style_preferences: Optional style preferences
            duration_seconds: Target video duration (1-8 seconds for Veo 3)
            data_sources: Optional list of data sources ("web", "upload")
            brand_name: Optional brand name for style mapping
            
        Returns:
            Dict containing the generated JSON prompt and workflow results
        """
        try:
            if not self.current_session["session_id"]:
                self.start_new_session()
            
            self.current_session["user_input"] = {
                "description": description,
                "style_preferences": style_preferences,
                "duration_seconds": duration_seconds,
                "data_sources": data_sources or ["web"],
                "brand_name": brand_name
            }
            self.current_session["status"] = "generating"
            
            self.logger.info(f"Starting JSON prompt generation workflow - Session: {self.current_session['session_id']} - Description: {description[:100]}")
            
            # Step 1: Data Gathering (same as YAML workflow)
            self.logger.info("Step 1: Data gathering")
            data_input = DataGatheringInput(
                query=description,
                sources=data_sources or ["web"],
                max_results=5
            )
            
            data_output = self.data_gathering_tool.execute(data_input)
            if not data_output.success:
                raise Exception(f"Data gathering failed: {data_output.error_message}")
            
            self.current_session["gathered_data"] = data_output
            
            # Step 2: JSON Prompt Generation (replaces metadata + timeline + YAML compilation)
            self.logger.info("Step 2: JSON prompt generation")
            
            # Prepare input for JSON prompt generator
            json_input = JSONPromptGeneratorInput(
                description=description,
                style_preferences=style_preferences,
                gathered_data=data_output.dict() if data_output else None,
                duration_seconds=duration_seconds
            )
            
            # Generate JSON prompt using the tool
            json_output = self.json_prompt_generator_tool.execute(json_input)
            if not json_output.success:
                raise Exception(f"JSON prompt generation failed: {json_output.error_message}")
            
            # Extract the JSON prompt
            json_prompt = json_output.json_prompt
            
            # Convert to JSON string for consistency with existing workflow
            import json
            json_prompt_str = json.dumps(json_prompt.dict(), indent=2)
            
            self.current_session["json_prompt"] = json_prompt_str
            self.current_session["status"] = "completed"
            
            self.logger.info(f"JSON prompt generation completed successfully - Session: {self.current_session['session_id']}")
            
            return {
                "success": True,
                "session_id": self.current_session["session_id"],
                "json_prompt": json_prompt_str,
                "prompt_data": json_prompt.dict(),
                "gathered_data_summary": {
                    "sources_count": len(data_output.gathered_data),
                    "key_elements": data_output.key_elements,
                    "assembled_elements": data_output.assembled_elements
                }
            }
            
        except Exception as e:
            self.current_session["status"] = "error"
            self.logger.error(f"JSON prompt generation failed - Session: {self.current_session.get('session_id')} - Error: {str(e)}")
            
            return {
                "success": False,
                "error": str(e),
                "session_id": self.current_session.get("session_id"),
                "partial_results": self._get_partial_results()
            }

    def generate_image_to_video_json_prompt(
        self,
        animation_prompt: str,
        image_url: str,
        image_description: Optional[str] = None,
        style_preferences: Optional[str] = None,
        enhance_prompt: bool = False
    ) -> Dict[str, Any]:
        """
        Generate an enhanced JSON prompt specifically for image-to-video generation.
        
        This method creates a structured prompt that works well with static images,
        focusing on natural motion and animation that maintains image quality.
        
        Args:
            animation_prompt: Basic description of desired animation
            image_url: URL of the source image
            image_description: Optional description of image content
            style_preferences: Optional style preferences
            enhance_prompt: Whether to use LLM enhancement
            
        Returns:
            Dict containing enhanced prompt and metadata
        """
        try:
            self.logger.info(f"Generating image-to-video JSON prompt for: {animation_prompt[:50]}...")
            
            if not self.current_session["session_id"]:
                self.start_new_session()
            
            # Use the image-to-video generator tool
            from tools.image_to_video_generator import ImageToVideoInput
            
            enhancement_input = ImageToVideoInput(
                description=animation_prompt,
                image_description=image_description,
                style_preferences=style_preferences,
                duration_seconds=8
            )
            
            # Get enhanced prompt
            if enhance_prompt:
                enhancement_result = self.image_to_video_generator_tool.execute(enhancement_input)
                
                if enhancement_result.success:
                    enhanced_prompt = enhancement_result.enhanced_prompt
                    animation_type = enhancement_result.animation_type
                    motion_elements = enhancement_result.motion_elements
                    enhancement_applied = True
                else:
                    # Fallback to original if enhancement fails
                    enhanced_prompt = animation_prompt
                    animation_type = "subtle"
                    motion_elements = ["natural movement"]
                    enhancement_applied = False
                    self.logger.warning(f"Enhancement failed: {enhancement_result.error_message}")
            else:
                enhanced_prompt = animation_prompt
                animation_type = "subtle"
                motion_elements = ["natural movement"]
                enhancement_applied = False
            
            # Create JSONPromptSchema for consistent structure
            from models import JSONPromptSchema, MotionModel, AudioModel
            
            # Create motion model based on animation type
            motion = MotionModel(
                type=animation_type,
                details=f"{animation_type} animation with {', '.join(motion_elements[:3])}"
            )
            
            # Create audio model with context awareness
            audio = self._create_contextual_audio(enhanced_prompt, image_description)
            
            # Create the JSON prompt schema
            json_prompt = JSONPromptSchema(
                description=enhanced_prompt,
                style=style_preferences or "cinematic, natural motion, high quality",
                camera="smooth cinematography, stable shots" if animation_type != "camera" else "dynamic camera movements, smooth transitions",
                lighting="natural, well-balanced lighting that enhances the scene",
                environment="image-based setting with realistic atmosphere",
                elements=motion_elements + ([image_description] if image_description else []),
                motion=motion,
                ending="natural completion of the animation sequence",
                audio=audio,
                text_overlay="none",
                format="16:9",
                keywords=motion_elements[:3]
            )
            
            # Convert to JSON string for consistency with text-to-video workflow
            import json
            json_prompt_str = json.dumps(json_prompt.model_dump(), indent=2)
            
            return {
                "success": True,
                "enhanced_prompt": json_prompt_str,  # Return JSON string as the enhanced prompt
                "json_prompt": json_prompt,  # Keep object for UI display
                "original_prompt": animation_prompt,
                "animation_type": animation_type,
                "motion_elements": motion_elements,
                "enhancement_applied": enhancement_applied,
                "image_url": image_url,
                "session_id": self.current_session["session_id"]
            }
            
        except Exception as e:
            self.logger.error(f"Image-to-video JSON prompt generation failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "enhanced_prompt": animation_prompt,  # Fallback to original
                "session_id": self.current_session.get("session_id")
            }

    def generate_image_to_video(
        self,
        prompt: str,
        image_url: str,
        duration: str = "8s",
        generate_audio: bool = True,
        enhance_prompt: bool = False,
        image_description: Optional[str] = None,
        style_preferences: Optional[str] = None,
        use_fast_mode: bool = False
    ) -> Dict[str, Any]:
        """
        Generate a video from an image using enhanced prompt.
        
        Args:
            prompt: Text prompt describing how the image should be animated
            image_url: URL of the input image to animate
            duration: Video duration (only "8s" supported)
            generate_audio: Whether to generate audio
            enhance_prompt: Whether to enhance the prompt using LLM
            image_description: Optional description of the image content
            style_preferences: Optional style preferences
            use_fast_mode: Use fast endpoint (60-80% cheaper, slightly lower quality)
            
        Returns:
            Dict containing generation results
        """
        try:
            self.logger.info(f"Starting image-to-video generation - Image: {image_url[:50]}...")
            
            # Enhance prompt if requested
            enhanced_prompt = prompt
            if enhance_prompt:
                try:
                    from tools.image_to_video_generator import ImageToVideoInput
                    
                    enhancement_input = ImageToVideoInput(
                        description=prompt,
                        image_description=image_description,
                        style_preferences=style_preferences,
                        duration_seconds=8  # Veo3 constraint
                    )
                    
                    enhancement_result = self.image_to_video_generator_tool.execute(enhancement_input)
                    
                    if enhancement_result.success:
                        enhanced_prompt = enhancement_result.enhanced_prompt
                        self.logger.info(f"Prompt enhanced using {enhancement_result.animation_type} animation type")
                    else:
                        self.logger.warning(f"Prompt enhancement failed: {enhancement_result.error_message}")
                
                except Exception as e:
                    self.logger.warning(f"Prompt enhancement failed, using original: {e}")
            
            # Submit to FAL.ai image-to-video endpoint
            response = self.fal_service.submit_image_to_video(
                prompt=enhanced_prompt,
                image_url=image_url,
                duration=duration,
                generate_audio=generate_audio,
                use_fast_mode=use_fast_mode
            )
            
            # Update session
            self.current_session["video_request"] = response
            
            # Add to session management if user is authenticated
            if self.user_session:
                video_request = self.session_manager.add_video_request(
                    session_id=self.user_session.session_id,
                    prompt=enhanced_prompt,
                    prompt_format="image-to-video",
                    description=f"Image animation: {prompt[:50]}...",
                    aspect_ratio="16:9",  # Image-to-video maintains aspect ratio
                    duration=8,  # Convert "8s" to int
                    fal_response=response
                )
                self.logger.info(f"Image-to-video request {response.request_id} added to user session {self.user_session.session_id}")
            
            return {
                "success": True,
                "request_id": response.request_id,
                "status": response.status,
                "duration": duration,
                "generate_audio": generate_audio,
                "enhanced_prompt": enhanced_prompt,
                "original_prompt": prompt,
                "image_url": image_url,
                "prompt_enhanced": enhance_prompt and enhanced_prompt != prompt,
                "session_id": self.current_session["session_id"],
                "user_session_id": self.user_session.session_id if self.user_session else None,
                "estimated_cost": self._estimate_image_to_video_cost(generate_audio)
            }
            
        except Exception as e:
            self.logger.error(f"Image-to-video generation failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "session_id": self.current_session.get("session_id")
            }

    def generate_video(
        self, 
        prompt: Optional[str] = None, 
        aspect_ratio: str = "16:9",
        duration: Optional[str] = None,
        resolution: str = "720p",
        enhance_prompt: bool = False,
        generate_audio: bool = True,
        negative_prompt: Optional[str] = None,
        seed: Optional[int] = None,
        use_fast_mode: bool = False
    ) -> Dict[str, Any]:
        """
        Generate video using the enhanced FAL Veo 3 service with full parameter support.
        
        Args:
            prompt: Optional JSON or YAML prompt. If None, uses current session prompt.
            aspect_ratio: Video aspect ratio (16:9, 9:16, 1:1)
            duration: Video duration string (currently only "8s" supported)
            resolution: Video resolution (720p, 1080p)
            enhance_prompt: Whether to enhance the prompt automatically
            generate_audio: Whether to generate audio (saves 33% credits if false)
            negative_prompt: Optional negative prompt to guide generation
            seed: Optional seed for reproducible generation
            use_fast_mode: Use fast endpoint (60-80% cheaper, slightly lower quality)
            
        Returns:
            Dict containing video generation request information
        """
        try:
            # Use current session prompt if none provided
            if prompt is None:
                # Try JSON prompt first (preferred), then fall back to YAML
                if self.current_session.get("json_prompt"):
                    prompt = self.current_session["json_prompt"]
                    prompt_type = "JSON"
                elif self.current_session.get("yaml_prompt"):
                    prompt = self.current_session["yaml_prompt"]
                    prompt_type = "YAML"
                else:
                    raise Exception("No prompt available. Generate prompt first.")
            else:
                # Auto-detect prompt type
                prompt_type = "JSON" if prompt.strip().startswith('{') else "YAML"
            
            # Set default duration if not provided
            if duration is None:
                duration = "8s"  # Default to 8 seconds for Veo 3
            
            # Validate resolution
            valid_resolutions = ["720p", "1080p"]
            if resolution not in valid_resolutions:
                self.logger.warning(f"Invalid resolution {resolution}, defaulting to 720p")
                resolution = "720p"
            
            self.logger.info(f"Submitting structured {prompt_type} prompt to FAL.ai")
            self.logger.info(f"Parameters: duration={duration}, aspect_ratio={aspect_ratio}, resolution={resolution}")
            self.logger.info(f"Options: enhance_prompt={enhance_prompt}, generate_audio={generate_audio}")
            
            # Submit structured prompt to enhanced FAL service
            response = self.fal_service.submit_prompt(
                prompt=prompt,
                aspect_ratio=aspect_ratio,
                duration=duration,
                resolution=resolution,
                enhance_prompt=enhance_prompt,
                generate_audio=generate_audio,
                negative_prompt=negative_prompt,
                seed=seed,
                use_fast_mode=use_fast_mode
            )
            
            self.current_session["video_request"] = response
            
            # Add to session management if user is authenticated
            if self.user_session:
                user_description = self.current_session.get("user_input", {}).get("description", "Video generation")
                video_request = self.session_manager.add_video_request(
                    session_id=self.user_session.session_id,
                    prompt=prompt,
                    prompt_format=prompt_type,
                    description=user_description,
                    aspect_ratio=aspect_ratio,
                    duration=8,  # Convert duration string to int (currently only 8s supported)
                    fal_response=response
                )
                self.logger.info(f"Video request {response.request_id} added to user session {self.user_session.session_id}")
            
            return {
                "success": True,
                "request_id": response.request_id,
                "status": response.status,
                "duration": duration,
                "aspect_ratio": aspect_ratio,
                "resolution": resolution,
                "enhance_prompt": enhance_prompt,
                "generate_audio": generate_audio,
                "prompt_type": prompt_type,
                "session_id": self.current_session["session_id"],
                "user_session_id": self.user_session.session_id if self.user_session else None,
                "estimated_cost": self._estimate_generation_cost(duration, resolution, generate_audio)
            }
            
        except Exception as e:
            self.logger.error(f"Video generation failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "session_id": self.current_session.get("session_id")
            }

    def edit_image(
        self, 
        prompt: str,
        image_urls: List[str],
        editing_intent: str = "enhance",
        num_images: int = 1,
        output_format: str = "jpeg",
        prepare_for_veo3: bool = True
    ) -> Dict[str, Any]:
        """
        Edit existing images using natural language prompts.
        
        Args:
            prompt: Natural language description of desired changes
            image_urls: List of image URLs to edit
            editing_intent: Type of editing (enhance, transform, style, product, brand, cinematic)
            num_images: Number of edited images to generate (1-4)
            output_format: Output format (jpeg or png)
            prepare_for_veo3: Whether to prepare results for video generation
            
        Returns:
            Dict containing editing results and metadata
        """
        try:
            self.logger.info(f"Starting image editing with prompt: {prompt[:100]}...")
            
            # Create input for the image editing tool
            tool_input = ImageEditingToolInput(
                operation="edit",
                prompt=prompt,
                image_urls=image_urls,
                editing_intent=editing_intent,
                num_images=num_images,
                output_format=output_format,
                prepare_for_veo3=prepare_for_veo3
            )
            
            # Validate input
            validation = self.image_editing_tool.validate_input(tool_input)
            if not validation["valid"]:
                raise ValueError(f"Invalid input: {', '.join(validation['errors'])}")
            
            # Execute image editing
            result = self.image_editing_tool.execute(tool_input)
            
            if result.success:
                # Save to session manager as an ImageRequest
                if self.user_session:
                    try:
                        # Extract image URLs from result
                        output_image_urls = [img.get('url') for img in result.images if img.get('url')]
                        
                        # Add image request to session manager
                        image_request = self.session_manager.add_image_request(
                            session_id=self.user_session.session_id,
                            operation="edit",
                            prompt=result.enhanced_prompt,  # Use the enhanced prompt
                            input_image_urls=image_urls,
                            editing_intent=editing_intent,
                            request_id=result.request_id,
                            status="completed"
                        )
                        
                        # Update with results
                        self.session_manager.update_image_status(
                            request_id=result.request_id,
                            status="completed",
                            output_image_urls=output_image_urls,
                            description=result.description
                        )
                        
                        # Download and store images locally
                        if output_image_urls:
                            local_paths = self.session_manager.download_and_store_images(
                                request_id=result.request_id,
                                image_urls=output_image_urls
                            )
                            self.logger.info(f"Downloaded {len(local_paths)} images to local storage")
                        
                    except Exception as e:
                        self.logger.error(f"Failed to save image request to session: {e}")
                
                # Update current session for UI display (backward compatibility)
                if not hasattr(self.current_session, "edited_images"):
                    self.current_session["edited_images"] = []
                
                self.current_session["edited_images"].append({
                    "request_id": result.request_id,
                    "images": result.images,
                    "prompt": prompt,
                    "enhanced_prompt": result.enhanced_prompt,
                    "editing_intent": editing_intent,
                    "veo3_ready": result.veo3_ready,
                    "created_at": datetime.now().isoformat()
                })
                
                self.logger.info(f"Image editing completed successfully: {result.request_id}")
                
                return {
                    "success": True,
                    "request_id": result.request_id,
                    "images": result.images,
                    "description": result.description,
                    "enhanced_prompt": result.enhanced_prompt,
                    "original_prompt": prompt,
                    "editing_intent": editing_intent,
                    "veo3_ready": result.veo3_ready,
                    "num_images": len(result.images),
                    "session_id": self.current_session.get("session_id"),
                    "user_session_id": self.user_session.session_id if self.user_session else None
                }
            else:
                raise Exception(result.description)
                
        except Exception as e:
            self.logger.error(f"Image editing failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "session_id": self.current_session.get("session_id")
            }

    def create_image(
        self, 
        prompt: str,
        num_images: int = 1,
        output_format: str = "jpeg",
        prepare_for_veo3: bool = True
    ) -> Dict[str, Any]:
        """
        Create new images from text descriptions.
        
        Args:
            prompt: Natural language description of desired image
            num_images: Number of images to generate (1-4)
            output_format: Output format (jpeg or png)
            prepare_for_veo3: Whether to prepare results for video generation
            
        Returns:
            Dict containing creation results and metadata
        """
        try:
            self.logger.info(f"Starting image creation with prompt: {prompt[:100]}...")
            
            # Create input for the image editing tool
            tool_input = ImageEditingToolInput(
                operation="create",
                prompt=prompt,
                image_urls=[],  # Not needed for creation
                editing_intent="product",  # Default for ad content
                num_images=num_images,
                output_format=output_format,
                prepare_for_veo3=prepare_for_veo3
            )
            
            # Validate input
            validation = self.image_editing_tool.validate_input(tool_input)
            if not validation["valid"]:
                raise ValueError(f"Invalid input: {', '.join(validation['errors'])}")
            
            # Execute image creation
            result = self.image_editing_tool.execute(tool_input)
            
            if result.success:
                # Save to session manager as an ImageRequest
                if self.user_session:
                    try:
                        # Extract image URLs from result
                        output_image_urls = [img.get('url') for img in result.images if img.get('url')]
                        
                        # Add image request to session manager
                        image_request = self.session_manager.add_image_request(
                            session_id=self.user_session.session_id,
                            operation="create",
                            prompt=result.enhanced_prompt,  # Use the enhanced prompt
                            input_image_urls=[],  # Empty for creation
                            editing_intent="product",  # Default for ad content
                            request_id=result.request_id,
                            status="completed"
                        )
                        
                        # Update with results
                        self.session_manager.update_image_status(
                            request_id=result.request_id,
                            status="completed",
                            output_image_urls=output_image_urls,
                            description=result.description
                        )
                        
                        # Download and store images locally
                        if output_image_urls:
                            local_paths = self.session_manager.download_and_store_images(
                                request_id=result.request_id,
                                image_urls=output_image_urls
                            )
                            self.logger.info(f"Downloaded {len(local_paths)} created images to local storage")
                        
                    except Exception as e:
                        self.logger.error(f"Failed to save image request to session: {e}")
                
                # Update session with created images (backward compatibility)
                if not hasattr(self.current_session, "created_images"):
                    self.current_session["created_images"] = []
                
                self.current_session["created_images"].append({
                    "request_id": result.request_id,
                    "images": result.images,
                    "prompt": prompt,
                    "enhanced_prompt": result.enhanced_prompt,
                    "veo3_ready": result.veo3_ready,
                    "created_at": datetime.now().isoformat()
                })
                
                self.logger.info(f"Image creation completed successfully: {result.request_id}")
                
                return {
                    "success": True,
                    "request_id": result.request_id,
                    "images": result.images,
                    "description": result.description,
                    "enhanced_prompt": result.enhanced_prompt,
                    "original_prompt": prompt,
                    "veo3_ready": result.veo3_ready,
                    "num_images": len(result.images),
                    "session_id": self.current_session.get("session_id"),
                    "user_session_id": self.user_session.session_id if self.user_session else None
                }
            else:
                raise Exception(result.description)
                
        except Exception as e:
            self.logger.error(f"Image creation failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "session_id": self.current_session.get("session_id")
            }

    def get_image_editing_history(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get the history of image editing and creation operations.
        
        Args:
            session_id: Optional session ID to filter by
            
        Returns:
            Dict containing image editing history
        """
        try:
            history = {
                "edited_images": [],
                "created_images": [],
                "total_operations": 0
            }
            
            # Get from current session
            if self.current_session.get("edited_images"):
                history["edited_images"].extend(self.current_session["edited_images"])
            
            if self.current_session.get("created_images"):
                history["created_images"].extend(self.current_session["created_images"])
            
            # Get from user session if available
            if self.user_session:
                user_data = self.session_manager.get_custom_data(
                    session_id=self.user_session.session_id,
                    key="image_editing"
                )
                if user_data:
                    history["user_session_data"] = user_data
            
            history["total_operations"] = len(history["edited_images"]) + len(history["created_images"])
            
            return {
                "success": True,
                "history": history,
                "session_id": self.current_session.get("session_id"),
                "user_session_id": self.user_session.session_id if self.user_session else None
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get image editing history: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def check_video_status(self, request_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Check the status of a video generation request.
        
        Args:
            request_id: Optional request ID. If None, uses current session request.
            
        Returns:
            Dict containing current status information
        """
        try:
            if request_id is None:
                if not self.current_session["video_request"]:
                    raise Exception("No video request found in current session")
                request_id = self.current_session["video_request"].request_id
            
            response = self.fal_service.check_status(request_id)
            
            return {
                "success": True,
                "request_id": request_id,
                "status": response.status,
                "video_url": response.video_url,
                "error": response.error,
                "session_id": self.current_session["session_id"]
            }
            
        except Exception as e:
            self.logger.error(f"Status check failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "request_id": request_id
            }
    
    def get_session_state(self) -> Dict[str, Any]:
        """
        Get the current state of the workflow session.
        
        Returns:
            Dict containing session state information
        """
        return {
            "session_id": self.current_session["session_id"],
            "status": self.current_session["status"],
            "start_time": self.current_session["start_time"].isoformat() if self.current_session["start_time"] else None,
            "has_user_input": self.current_session["user_input"] is not None,
            "has_gathered_data": self.current_session["gathered_data"] is not None,
            "has_metadata": self.current_session["metadata"] is not None,
            "has_timeline": self.current_session["timeline"] is not None,
            "has_yaml_prompt": self.current_session["yaml_prompt"] is not None,
            "has_video_request": self.current_session["video_request"] is not None
        }
    
    def _load_config_from_env(self) -> AppConfig:
        """Load configuration from environment variables."""
        return AppConfig(
            brave_api_key=os.getenv("BRAVE_API_KEY", ""),
            fal_api_key=os.getenv("FAL_KEY", ""),
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
            streamlit_auth_user=os.getenv("STREAMLIT_AUTH_USER", "admin"),
            streamlit_auth_pass=os.getenv("STREAMLIT_AUTH_PASS", "password"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            max_video_duration=int(os.getenv("MAX_VIDEO_DURATION", "8")),
            llm_model=os.getenv("LLM_MODEL", "anthropic/claude-3.5-sonnet")
        )
    
    def _setup_logging(self):
        """Setup structured logging for the application."""
        logging.basicConfig(
            level=getattr(logging, self.config.log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('data/logs/agent.log'),
                logging.StreamHandler()
            ]
        )

    # Session Management Methods

    def set_user(self, username: str):
        """
        Set the current user for session management.
        
        Args:
            username: Username to set as current user
        """
        self.user_id = create_user_id(username)
        self.user_session = self.session_manager.get_active_session(self.user_id)
        if not self.user_session:
            self.user_session = self.session_manager.create_user_session(self.user_id)
        self.logger.info(f"User set to {username} (ID: {self.user_id})")

    def get_user_video_history(self) -> List[Dict[str, Any]]:
        """
        Get video generation history for the current user.
        
        Returns:
            List of video requests with their status and metadata
        """
        if not self.user_session:
            return []
        
        history = []
        for request in self.user_session.video_requests:
            history.append({
                "request_id": request.request_id,
                "description": request.description,
                "status": request.status,
                "created_at": request.created_at.isoformat(),
                "updated_at": request.updated_at.isoformat(),
                "duration": request.duration,
                "aspect_ratio": request.aspect_ratio,
                "prompt_format": request.prompt_format,
                "video_url": request.video_url,
                "local_video_path": request.local_video_path,
                "error_message": request.error_message
            })
        
        # Sort by creation time (newest first)
        history.sort(key=lambda x: x["created_at"], reverse=True)
        return history

    def get_active_video_requests(self) -> List[Dict[str, Any]]:
        """
        Get currently processing video requests for the current user.
        
        Returns:
            List of active video requests
        """
        if not self.user_session:
            return []
        
        active_requests = []
        for request in self.user_session.get_active_requests():
            active_requests.append({
                "request_id": request.request_id,
                "description": request.description,
                "status": request.status,
                "created_at": request.created_at.isoformat(),
                "duration": request.duration,
                "aspect_ratio": request.aspect_ratio,
                "prompt_format": request.prompt_format
            })
        
        return active_requests

    def check_video_status(self, request_id: str) -> Dict[str, Any]:
        """
        Check the status of a video generation request with session updates.
        
        Args:
            request_id: Video request identifier
            
        Returns:
            Dict containing video status and details
        """
        try:
            # Check status from FAL.ai
            response = self.fal_service.check_status(request_id)
            
            # Update session management
            if self.user_session:
                self.session_manager.update_video_status(
                    request_id=request_id,
                    status=response.status,
                    video_url=response.video_url,
                    error_message=response.error
                )
            
            # Download video if completed
            if response.status.lower() == "completed" and response.video_url:
                # Attempt to download and store locally
                local_path = self.session_manager.download_and_store_video(request_id, response.video_url)
                if local_path:
                    self.logger.info(f"Video {request_id} downloaded to {local_path}")
            
            return {
                "success": True,
                "request_id": request_id,
                "status": response.status,
                "video_url": response.video_url,
                "error": response.error,
                "updated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error checking video status for {request_id}: {e}")
            return {
                "success": False,
                "request_id": request_id,
                "error": str(e)
            }

    def check_all_active_videos(self) -> Dict[str, Any]:
        """
        Check status of all active video requests for the current user.
        
        Returns:
            Dict containing status updates for all active videos
        """
        if not self.user_session:
            return {"success": True, "active_requests": [], "message": "No user session active"}
        
        active_requests = self.user_session.get_active_requests()
        if not active_requests:
            return {"success": True, "active_requests": [], "message": "No active video requests"}
        
        request_ids = [req.request_id for req in active_requests]
        
        # Batch check status
        status_results = self.fal_service.batch_status_check(request_ids)
        
        updates = []
        for request_id, response in status_results.items():
            # Update session management
            self.session_manager.update_video_status(
                request_id=request_id,
                status=response.status,
                video_url=response.video_url,
                error_message=response.error
            )
            
            # Download completed videos
            if response.status.lower() == "completed" and response.video_url:
                local_path = self.session_manager.download_and_store_video(request_id, response.video_url)
                
            updates.append({
                "request_id": request_id,
                "status": response.status,
                "video_url": response.video_url,
                "error": response.error
            })
        
        return {
            "success": True,
            "active_requests": updates,
            "total_checked": len(updates)
        }

    def get_user_analytics(self) -> Dict[str, Any]:
        """
        Get analytics for the current user.
        
        Returns:
            Dict containing user analytics and statistics
        """
        if not self.user_id:
            return {"error": "No user set"}
        
        return self.session_manager.get_user_analytics(self.user_id)

    def download_video(self, request_id: str) -> Dict[str, Any]:
        """
        Download a completed video to local storage.
        
        Args:
            request_id: Video request identifier
            
        Returns:
            Dict containing download result
        """
        try:
            video_request = self.session_manager.get_video_request(request_id)
            if not video_request:
                return {"success": False, "error": "Video request not found"}
            
            if video_request.status.lower() != "completed":
                return {"success": False, "error": f"Video not completed - status: {video_request.status}"}
            
            if not video_request.video_url:
                return {"success": False, "error": "No video URL available"}
            
            # Check if already downloaded
            if video_request.local_video_path and os.path.exists(video_request.local_video_path):
                return {
                    "success": True,
                    "local_path": video_request.local_video_path,
                    "message": "Video already downloaded"
                }
            
            # Download video
            local_path = self.session_manager.download_and_store_video(request_id, video_request.video_url)
            
            if local_path:
                return {
                    "success": True,
                    "local_path": local_path,
                    "video_url": video_request.video_url
                }
            else:
                return {"success": False, "error": "Download failed"}
                
        except Exception as e:
            self.logger.error(f"Error downloading video {request_id}: {e}")
            return {"success": False, "error": str(e)}
    
    def _get_partial_results(self) -> Dict[str, Any]:
        """Get partial results when workflow fails."""
        return {
            "gathered_data": self.current_session["gathered_data"].dict() if self.current_session["gathered_data"] else None,
            "metadata": self.current_session["metadata"].dict() if self.current_session["metadata"] else None,
            "timeline": [step.dict() for step in self.current_session["timeline"].timeline] if self.current_session["timeline"] else None
        }
    
    def _estimate_image_to_video_cost(self, generate_audio: bool) -> Dict[str, Any]:
        """
        Estimate the cost/credits for image-to-video generation.
        
        Args:
            generate_audio: Whether audio will be generated
            
        Returns:
            Dict containing cost estimation
        """
        # Base cost for image-to-video (typically similar to text-to-video)
        base_cost = 1.0
        
        # Audio savings (33% less credits if disabled according to docs)
        audio_multiplier = 1.0 if generate_audio else 0.67
        
        estimated_cost = base_cost * audio_multiplier
        
        return {
            "estimated_credits": estimated_cost,
            "audio_multiplier": audio_multiplier,
            "generate_audio": generate_audio,
            "duration": "8s",  # Fixed for Veo3
            "cost_breakdown": {
                "base": base_cost,
                "audio_factor": audio_multiplier
            },
            "savings_tip": "Disable audio generation to save 33% credits" if generate_audio else None
        }

    def _estimate_generation_cost(self, duration: str, resolution: str, generate_audio: bool) -> Dict[str, Any]:
        """
        Estimate the cost/credits for video generation.
        
        Args:
            duration: Video duration string
            resolution: Video resolution
            generate_audio: Whether audio will be generated
            
        Returns:
            Dictionary with cost estimation
        """
        try:
            if hasattr(self.fal_service, 'estimate_cost'):
                return self.fal_service.estimate_cost(duration, resolution, generate_audio)
            else:
                # Fallback estimation
                base_cost = 1.0
                resolution_multiplier = 1.5 if resolution == "1080p" else 1.0
                audio_multiplier = 1.0 if generate_audio else 0.67
                
                return {
                    "estimated_credits": base_cost * resolution_multiplier * audio_multiplier,
                    "resolution": resolution,
                    "duration": duration,
                    "generate_audio": generate_audio,
                    "note": "Estimated cost - actual may vary"
                }
        except Exception as e:
            self.logger.warning(f"Cost estimation failed: {e}")
            return {"estimated_credits": "unknown", "error": str(e)}

    def _create_contextual_audio(self, prompt: str, image_description: Optional[str] = None) -> AudioModel:
        """
        Create contextually appropriate audio based on scene content.
        
        Args:
            prompt: The animation prompt
            image_description: Optional description of the image content
            
        Returns:
            AudioModel with contextually appropriate audio settings
        """
        from models import AudioModel
        
        # Combine prompt and image description for analysis
        content = f"{prompt} {image_description or ''}".lower()
        
        # Default audio
        music = "ambient background"
        sfx = "natural sound effects and ambient audio"
        
        # Music/performance detection
        if any(word in content for word in ["rapper", "hip hop", "rap", "beat", "mc", "freestyle"]):
            if "boom bap" in content or "boom-bap" in content:
                music = "boom bap hip hop beat"
                sfx = "studio ambiance, mic handling, vinyl crackle"
            elif "trap" in content:
                music = "trap beat with hi-hats"
                sfx = "studio atmosphere, 808 reverb"
            else:
                music = "hip hop instrumental beat"
                sfx = "studio ambiance, microphone handling"
        
        elif any(word in content for word in ["musician", "guitar", "piano", "violin", "instrument"]):
            if "jazz" in content:
                music = "smooth jazz instrumental"
                sfx = "jazz club ambiance, instrument resonance"
            elif "rock" in content or "guitar" in content:
                music = "rock instrumental background"
                sfx = "electric guitar ambiance, amp buzz"
            elif "classical" in content or "piano" in content:
                music = "classical instrumental background"
                sfx = "concert hall ambiance, key presses"
            else:
                music = "musical instrumental background"
                sfx = "studio ambiance, instrument sounds"
        
        elif any(word in content for word in ["singer", "vocal", "song", "singing"]):
            music = "melodic vocal accompaniment"
            sfx = "recording studio ambiance, breath sounds"
        
        # Activity-based detection
        elif any(word in content for word in ["cooking", "kitchen", "chef", "food", "recipe"]):
            music = "warm ambient cooking style"
            sfx = "kitchen sounds, sizzling, utensil clinking"
        
        elif any(word in content for word in ["workout", "gym", "fitness", "exercise", "training"]):
            music = "energetic upbeat motivational"
            sfx = "gym ambiance, equipment sounds, breathing"
        
        elif any(word in content for word in ["office", "business", "corporate", "meeting", "work"]):
            music = "professional corporate background"
            sfx = "office ambiance, keyboard typing, paper shuffling"
        
        elif any(word in content for word in ["nature", "forest", "beach", "ocean", "mountain", "outdoor"]):
            music = "natural ambient atmospheric"
            sfx = "wind, water, birds, natural environment"
        
        elif any(word in content for word in ["car", "driving", "road", "automotive", "engine"]):
            music = "dynamic automotive soundtrack"
            sfx = "engine sounds, road noise, car interior"
        
        elif any(word in content for word in ["technology", "tech", "computer", "digital", "innovation"]):
            music = "modern tech background"
            sfx = "electronic beeps, computer sounds, digital effects"
        
        elif any(word in content for word in ["fashion", "model", "runway", "style", "clothing"]):
            music = "stylish fashion background"
            sfx = "camera clicks, fabric sounds, footsteps"
        
        return AudioModel(
            voice_over="none",
            music=music,
            sfx=sfx
        )
