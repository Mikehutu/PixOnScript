"""
Pydantic models and schema definitions for the Veo 3 Prompt-Generating Ad Agent.

This module defines the data structures used throughout the application, including:
- JSON prompt schema for Veo 3 API (replacing YAML)
- Tool input/output models
- Configuration and validation models

The schema ensures consistent data flow from user input to video generation.
"""

from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, validator
from datetime import datetime
import json
import yaml


class MotionModel(BaseModel):
    """Represents motion/animation details in the video."""
    type: str = Field(..., description="Type of motion (e.g., 'logo-to-liquid-to-object', 'assembly', 'transformation')")
    details: str = Field(..., description="Detailed description of the motion sequence")


class AudioModel(BaseModel):
    """Represents audio elements in the video."""
    voice_over: str = Field(default="none", description="Voice over description or 'none'")
    music: str = Field(default="ambient background", description="Background music description")
    sfx: str = Field(..., description="Sound effects description")


class JSONPromptSchema(BaseModel):
    """
    Complete JSON prompt schema for Veo 3 video generation.
    
    This replaces the YAML format with a more structured JSON approach
    that provides clearer instructions to FAL.ai Veo3 API.
    """
    description: str = Field(..., description="Main scene description")
    style: str = Field(..., description="Visual style keywords")
    camera: str = Field(..., description="Camera setup and movements")
    lighting: str = Field(..., description="Lighting setup and mood")
    environment: str = Field(..., description="Environment/setting description")
    elements: List[str] = Field(..., description="Key visual elements in the scene")
    motion: MotionModel = Field(..., description="Motion and animation details")
    ending: str = Field(..., description="How the video concludes")
    audio: AudioModel = Field(..., description="Audio elements")
    text_overlay: str = Field(default="none", description="Text overlays or 'none'")
    format: str = Field(default="16:9", description="Video aspect ratio")
    keywords: List[str] = Field(..., description="Important keywords for the video")

    @validator('format')
    def validate_format(cls, v):
        """Ensure format is in valid aspect ratio."""
        valid_formats = ["16:9", "9:16", "1:1", "4:3", "3:4"]
        if v not in valid_formats:
            raise ValueError(f"Format must be one of {valid_formats}")
        return v

    def to_json(self) -> str:
        """
        Convert the prompt schema to JSON format.
        
        Returns:
            str: JSON representation of the prompt
        """
        return json.dumps(self.dict(), indent=2)

    def to_text_prompt(self) -> str:
        """
        Convert JSON structure to a comprehensive text prompt for FAL.ai.
        
        Returns:
            str: Well-structured text prompt combining all elements
        """
        prompt_parts = []
        
        # Main description
        prompt_parts.append(self.description)
        
        # Environment and lighting
        prompt_parts.append(f"Environment: {self.environment}")
        prompt_parts.append(f"Lighting: {self.lighting}")
        
        # Camera work
        prompt_parts.append(f"Camera: {self.camera}")
        
        # Style
        prompt_parts.append(f"Style: {self.style}")
        
        # Key elements
        if self.elements:
            elements_text = ", ".join(self.elements)
            prompt_parts.append(f"Key elements: {elements_text}")
        
        # Motion details
        prompt_parts.append(f"Motion: {self.motion.details}")
        
        # Audio cues
        if self.audio.sfx and self.audio.sfx != "none":
            prompt_parts.append(f"Sound effects: {self.audio.sfx}")
        
        if self.audio.music and self.audio.music != "none":
            prompt_parts.append(f"Music: {self.audio.music}")
        
        # Ending
        prompt_parts.append(f"Ending: {self.ending}")
        
        # Join with periods and ensure reasonable length
        full_prompt = ". ".join(prompt_parts)
        
        # Add keywords as tags
        if self.keywords:
            keywords_text = ", ".join(self.keywords)
            full_prompt += f". Keywords: {keywords_text}"
        
        return full_prompt

    @classmethod
    def from_json(cls, json_str: str) -> 'JSONPromptSchema':
        """
        Create a JSONPromptSchema instance from JSON string.
        
        Args:
            json_str: JSON string to parse
            
        Returns:
            JSONPromptSchema: Parsed and validated prompt schema
        """
        data = json.loads(json_str)
        return cls(**data)


class MetadataModel(BaseModel):
    """
    Represents the metadata section of a Veo 3 prompt.
    
    This contains the core information about the video prompt including:
    - Basic identification and style information
    - Scene and camera setup descriptions
    - Visual elements that will appear in the video
    - Negative prompts to exclude unwanted content
    """
    prompt_name: str = Field(..., description="Brand Name + Action description")
    base_style: str = Field(default="cinematic, photorealistic, 4K", description="Visual style parameters")
    aspect_ratio: str = Field(default="16:9", description="Video aspect ratio")
    room_description: str = Field(..., description="Initial scene setting description")
    camera_setup: str = Field(..., description="Camera behavior and movement description")
    key_elements: List[str] = Field(default_factory=list, description="Initial visual components")
    assembled_elements: List[str] = Field(default_factory=list, description="Items that appear during assembly")
    negative_prompts: List[str] = Field(default_factory=list, description="Elements to exclude from generation")

    @validator('aspect_ratio')
    def validate_aspect_ratio(cls, v):
        """Ensure aspect ratio is in valid format."""
        valid_ratios = ["16:9", "9:16", "1:1", "4:3", "3:4"]
        if v not in valid_ratios:
            raise ValueError(f"Aspect ratio must be one of {valid_ratios}")
        return v


class TimelineStep(BaseModel):
    """
    Represents a single step in the video timeline.
    
    Each step defines:
    - Sequential order and timing
    - Visual action description
    - Audio/sound description
    - Optional additional parameters
    """
    sequence: int = Field(..., description="Sequential step number starting from 1")
    timestamp: str = Field(..., description="Time range in format 'MM:SS-MM:SS'")
    action: str = Field(..., description="Visual event or action description")
    audio: str = Field(..., description="Sound or audio description for this step")

    @validator('timestamp')
    def validate_timestamp(cls, v):
        """Ensure timestamp is in correct format."""
        try:
            # Basic format validation for MM:SS-MM:SS
            parts = v.split('-')
            if len(parts) != 2:
                raise ValueError("Timestamp must be in format 'MM:SS-MM:SS'")
            
            for part in parts:
                time_parts = part.split(':')
                if len(time_parts) != 2:
                    raise ValueError("Each time part must be in format 'MM:SS'")
                
                minutes, seconds = map(int, time_parts)
                if not (0 <= minutes <= 59) or not (0 <= seconds <= 59):
                    raise ValueError("Minutes and seconds must be between 0-59")
            
            return v
        except (ValueError, AttributeError) as e:
            raise ValueError(f"Invalid timestamp format: {e}")


class YAMLPromptSchema(BaseModel):
    """
    Complete YAML prompt schema for Veo 3 video generation.
    
    This is the main data structure that gets converted to YAML and sent to the FAL.ai API.
    It combines metadata and timeline information into a complete prompt specification.
    """
    metadata: MetadataModel = Field(..., description="Prompt metadata and configuration")
    timeline: List[TimelineStep] = Field(..., description="Sequential timeline of video events")

    def to_yaml(self) -> str:
        """
        Convert the prompt schema to YAML format.
        
        Returns:
            str: YAML representation of the prompt
        """
        # Convert to dict and then to YAML
        data = self.dict()
        return yaml.dump(data, default_flow_style=False, sort_keys=False, indent=2)

    @classmethod
    def from_yaml(cls, yaml_str: str) -> 'YAMLPromptSchema':
        """
        Create a YAMLPromptSchema instance from YAML string.
        
        Args:
            yaml_str: YAML string to parse
            
        Returns:
            YAMLPromptSchema: Parsed and validated prompt schema
        """
        data = yaml.safe_load(yaml_str)
        return cls(**data)

    def validate_timeline_sequence(self) -> bool:
        """
        Validate that timeline steps are properly sequenced.
        
        Returns:
            bool: True if timeline is valid
        """
        sequences = [step.sequence for step in self.timeline]
        expected_sequences = list(range(1, len(self.timeline) + 1))
        return sequences == expected_sequences


# Tool Input/Output Models for JSON Prompt Generation

class JSONPromptGeneratorInput(BaseModel):
    """Input model for generating JSON prompts directly."""
    description: str = Field(..., description="Natural language description of the video")
    style_preferences: Optional[str] = Field(None, description="Specific style preferences")
    gathered_data: Optional[Dict[str, Any]] = Field(None, description="Data from DataGatheringTool")
    duration_seconds: int = Field(default=8, description="Target video duration in seconds")


class JSONPromptGeneratorOutput(BaseModel):
    """Output model for JSON prompt generation."""
    json_prompt: JSONPromptSchema = Field(..., description="Generated JSON prompt")
    success: bool = Field(..., description="Whether generation was successful")
    error_message: Optional[str] = Field(None, description="Error message if unsuccessful")


# Legacy Tool Input/Output Models (for backward compatibility)

class DataGatheringInput(BaseModel):
    """Input model for DataGatheringTool."""
    query: str = Field(..., description="Search query for data gathering")
    sources: List[str] = Field(default=["web"], description="Data sources to use (web, upload, etc.)")
    max_results: int = Field(default=5, description="Maximum number of search results")


class DataGatheringOutput(BaseModel):
    """Output model for DataGatheringTool."""
    gathered_data: List[Dict[str, Any]] = Field(..., description="Collected data from various sources")
    key_elements: List[str] = Field(..., description="Extracted key visual elements")
    assembled_elements: List[str] = Field(..., description="Extracted assembly elements")
    success: bool = Field(..., description="Whether data gathering was successful")
    error_message: Optional[str] = Field(None, description="Error message if unsuccessful")


class MetadataGeneratorInput(BaseModel):
    """Input model for MetadataGeneratorTool."""
    description: str = Field(..., description="Natural language description of the video")
    style_preferences: Optional[str] = Field(None, description="Specific style preferences")
    gathered_data: Optional[Dict[str, Any]] = Field(None, description="Data from DataGatheringTool")


class MetadataGeneratorOutput(BaseModel):
    """Output model for MetadataGeneratorTool."""
    metadata: MetadataModel = Field(..., description="Generated metadata")
    success: bool = Field(..., description="Whether metadata generation was successful")
    error_message: Optional[str] = Field(None, description="Error message if unsuccessful")


class TimelineCreatorInput(BaseModel):
    """Input model for TimelineCreatorTool."""
    description: str = Field(..., description="Natural language description of the video")
    metadata: MetadataModel = Field(..., description="Generated metadata")
    duration_seconds: int = Field(default=8, description="Target video duration in seconds (max 8 for Veo 3)")


class TimelineCreatorOutput(BaseModel):
    """Output model for TimelineCreatorTool."""
    timeline: List[TimelineStep] = Field(..., description="Generated timeline steps")
    success: bool = Field(..., description="Whether timeline generation was successful")
    error_message: Optional[str] = Field(None, description="Error message if unsuccessful")


# FAL API Models

class FALVideoGenerationRequest(BaseModel):
    """
    Enhanced request model for FAL.ai Veo 3 API.
    
    Updated to match the official FAL.ai Veo3 API specification with all supported parameters.
    """
    prompt: str = Field(..., description="Text prompt describing the video you want to generate")
    aspect_ratio: str = Field(default="16:9", description="Video aspect ratio (16:9, 9:16, 1:1)")
    duration: str = Field(default="8s", description="Video duration (currently only 8s supported)")
    negative_prompt: Optional[str] = Field(None, description="Negative prompt to guide video generation")
    enhance_prompt: bool = Field(default=True, description="Whether to enhance the video generation")
    seed: Optional[int] = Field(None, description="Seed for reproducible video generation")
    resolution: str = Field(default="720p", description="Video resolution (720p, 1080p)")
    generate_audio: bool = Field(default=True, description="Whether to generate audio (33% less credits if false)")
    
    @validator('aspect_ratio')
    def validate_aspect_ratio(cls, v):
        """Ensure aspect ratio is valid."""
        valid_ratios = ["16:9", "9:16", "1:1"]
        if v not in valid_ratios:
            raise ValueError(f"Aspect ratio must be one of {valid_ratios}")
        return v
    
    @validator('duration')
    def validate_duration(cls, v):
        """Ensure duration is valid for Veo 3."""
        valid_durations = ["8s"]
        if v not in valid_durations:
            raise ValueError(f"Duration must be one of {valid_durations}")
        return v
    
    @validator('resolution')
    def validate_resolution(cls, v):
        """Ensure resolution is valid."""
        valid_resolutions = ["720p", "1080p"]
        if v not in valid_resolutions:
            raise ValueError(f"Resolution must be one of {valid_resolutions}")
        return v


class FALImageToVideoRequest(BaseModel):
    """
    Request model for FAL.ai Veo 3 Image-to-Video API.
    
    Based on the official FAL.ai Veo3 image-to-video API specification.
    This model handles image animation with text prompts.
    """
    prompt: str = Field(..., description="Text prompt describing how the image should be animated")
    image_url: str = Field(..., description="URL of the input image to animate (720p+ in 16:9 aspect ratio)")
    duration: str = Field(default="8s", description="Video duration (currently only 8s supported)")
    generate_audio: bool = Field(default=True, description="Whether to generate audio (33% less credits if false)")
    
    @validator('duration')
    def validate_duration(cls, v):
        """Ensure duration is valid for Veo 3."""
        valid_durations = ["8s"]
        if v not in valid_durations:
            raise ValueError(f"Duration must be one of {valid_durations}")
        return v
    
    @validator('image_url')
    def validate_image_url(cls, v):
        """Basic validation of image URL format."""
        if not v.startswith(('http://', 'https://')):
            raise ValueError("Image URL must be a valid HTTP/HTTPS URL")
        return v


class FALVideoGenerationResponse(BaseModel):
    """Response model from FAL.ai API."""
    request_id: str = Field(..., description="Unique request identifier")
    status: str = Field(..., description="Generation status")
    video_url: Optional[str] = Field(None, description="URL to generated video")
    error: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime = Field(default_factory=datetime.now, description="Request creation time")


# Configuration Models

class AppConfig(BaseModel):
    """Application configuration model."""
    brave_api_key: str = Field(..., description="Brave Search API key")
    fal_api_key: str = Field(..., description="FAL.ai API key")
    openrouter_api_key: str = Field(..., description="OpenRouter API key for LLM enhancement")
    streamlit_auth_user: str = Field(default="admin", description="Streamlit authentication username")
    streamlit_auth_pass: str = Field(default="password", description="Streamlit authentication password")
    log_level: str = Field(default="INFO", description="Logging level")
    max_video_duration: int = Field(default=8, description="Maximum video duration in seconds (Veo 3 limit)")
    llm_model: str = Field(default="anthropic/claude-3.5-sonnet", description="LLM model for prompt enhancement")


# Example YAML prompt for reference
EXAMPLE_YAML_PROMPT = """
metadata:
  prompt_name: "IKEA Furniture Assembly"
  base_style: "cinematic, photorealistic, 4K"
  aspect_ratio: "16:9"
  room_description: "Modern, well-lit living room with wooden floors"
  camera_setup: "Smooth camera movements, starting wide and focusing on details"
  key_elements:
    - "IKEA furniture box"
    - "Assembly instructions"
    - "Wooden furniture parts"
    - "Hardware and screws"
  assembled_elements:
    - "Completed bookshelf"
    - "Person assembling"
    - "Tools in use"
  negative_prompts:
    - "Blurry footage"
    - "Poor lighting"
    - "Cluttered background"

timeline:
  - sequence: 1
    timestamp: "00:00-00:02"
    action: "Close-up of IKEA box being opened, revealing neatly packed parts"
    audio: "Cardboard rustling, ambient room sound"
  - sequence: 2
    timestamp: "00:02-00:04"
    action: "Hands laying out wooden pieces and hardware on clean surface"
    audio: "Gentle placing sounds, organized arrangement"
  - sequence: 3
    timestamp: "00:04-00:06"
    action: "Time-lapse assembly sequence showing key connection points"
    audio: "Rhythmic building sounds, screwdriver clicks"
  - sequence: 4
    timestamp: "00:06-00:07"
    action: "Final assembly steps with close-up detail shots"
    audio: "Precise assembly sounds, focused work"
  - sequence: 5
    timestamp: "00:07-00:08"
    action: "Reveal of completed furniture piece in the room context"
    audio: "Satisfying completion sound, ambient room atmosphere"
"""
