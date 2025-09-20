"""
Image-to-Video Prompt Generator Tool

This tool enhances natural language descriptions into opt        try:
            self.logger.info(f"Generating image-to-video prompt for: {input_data.description[:50]}...")
            
            # Try LLM enhancement first if available
            if self.llm_service and hasattr(self.llm_service, 'api_enabled') and self.llm_service.api_enabled:
                try:
                    enhanced_result = self._generate_with_llm(input_data)
                    if enhanced_result:
                        return enhanced_result
                except Exception as e:
                    self.logger.warning(f"LLM enhancement failed: {e}")
            else:
                self.logger.info("LLM service not available or disabled, using fallback generation")
            
            # Fallback to hardcoded generation
            return self._generate_hardcoded(input_data) for
FAL.ai Veo3 image-to-video generation. It focuses on animation and motion
descriptions that work well with static images.
"""

import logging
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

from .base_tool import BaseTool

# Import LLMService with fallback handling
try:
    from ..llm_service import LLMService
except ImportError:
    try:
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(__file__)))
        from llm_service import LLMService
    except ImportError:
        LLMService = None


class ImageToVideoInput(BaseModel):
    """Input model for Image-to-Video prompt generation."""
    description: str = Field(..., description="Natural language description of desired animation")
    image_description: Optional[str] = Field(None, description="Description of the input image")
    style_preferences: Optional[str] = Field(None, description="Specific style preferences for animation")
    duration_seconds: int = Field(default=8, description="Target video duration in seconds")
    gathered_data: Optional[Dict[str, Any]] = Field(None, description="Optional research data")


class ImageToVideoOutput(BaseModel):
    """Output model for Image-to-Video prompt generation."""
    enhanced_prompt: str = Field(..., description="Enhanced prompt optimized for image-to-video")
    animation_type: str = Field(..., description="Type of animation (subtle, dynamic, transformation, etc.)")
    motion_elements: list = Field(..., description="Key motion elements identified")
    success: bool = Field(..., description="Whether generation was successful")
    error_message: Optional[str] = Field(None, description="Error message if unsuccessful")


class ImageToVideoGeneratorTool(BaseTool):
    """
    Tool for generating enhanced prompts for image-to-video generation.
    
    This tool specializes in creating prompts that work well with static images,
    focusing on natural motion, camera movements, and environmental effects
    that can bring images to life while maintaining visual consistency.
    """
    
    def __init__(self, llm_service=None):
        """
        Initialize the Image-to-Video Generator Tool.
        
        Args:
            llm_service: Optional LLM service for intelligent enhancement
        """
        super().__init__("ImageToVideoGenerator")
        self.llm_service = llm_service
        self.logger = logging.getLogger(__name__)
        
        # Animation categories and their characteristics
        self.animation_types = {
            "subtle": {
                "description": "Gentle, natural movements like breathing, blinking, hair movement",
                "keywords": ["gentle", "subtle", "natural", "breathing", "soft movement"]
            },
            "dynamic": {
                "description": "Active movements like walking, gesturing, object interaction",
                "keywords": ["active", "movement", "gesture", "walking", "interaction"]
            },
            "environmental": {
                "description": "Environmental effects like wind, water, lighting changes",
                "keywords": ["wind", "water", "lighting", "atmosphere", "environment"]
            },
            "camera": {
                "description": "Camera movements like zoom, pan, rotation around subject",
                "keywords": ["zoom", "pan", "rotate", "camera", "perspective"]
            },
            "transformation": {
                "description": "Object or scene transformations, morphing, state changes",
                "keywords": ["transform", "morph", "change", "evolve", "transition"]
            }
        }
    
    def execute(self, input_data: ImageToVideoInput) -> ImageToVideoOutput:
        """
        Generate an enhanced prompt for image-to-video generation.
        
        Args:
            input_data: Input containing description and preferences
            
        Returns:
            ImageToVideoOutput with enhanced prompt and metadata
        """
        try:
            self.logger.info(f"Generating image-to-video prompt for: {input_data.description[:50]}...")
            
            # Try LLM enhancement first if available
            if self.llm_service:
                try:
                    enhanced_result = self._generate_with_llm(input_data)
                    if enhanced_result:
                        return enhanced_result
                except Exception as e:
                    self.logger.warning(f"LLM enhancement failed, falling back to hardcoded: {e}")
            
            # Fallback to hardcoded generation
            return self._generate_hardcoded(input_data)
            
        except Exception as e:
            self.logger.error(f"Image-to-video prompt generation failed: {e}")
            return ImageToVideoOutput(
                enhanced_prompt="",
                animation_type="unknown",
                motion_elements=[],
                success=False,
                error_message=str(e)
            )
    
    def _generate_with_llm(self, input_data: ImageToVideoInput) -> Optional[ImageToVideoOutput]:
        """Generate enhanced prompt using LLM service."""
        try:
            system_prompt = """You are an expert at creating prompts for image-to-video AI generation using Veo3.

Your task is to enhance user descriptions into optimized prompts that will animate static images effectively.

Key principles for image-to-video prompts:
- Focus on motion and animation that works with existing image content
- Describe natural movements, camera work, and environmental effects
- Keep prompts concise but descriptive (under 200 words)
- Ensure motion is believable and not jarring
- Consider the 8-second duration constraint

Animation types to consider:
- Subtle: Natural breathing, blinking, hair movement, fabric sway
- Dynamic: Walking, gesturing, object interaction, facial expressions
- Environmental: Wind effects, water movement, lighting changes, atmosphere
- Camera: Zoom in/out, pan, rotation, perspective shifts
- Transformation: Object changes, morphing, state transitions

Respond in this exact JSON format:
{
  "enhanced_prompt": "Your enhanced prompt here",
  "animation_type": "one of: subtle, dynamic, environmental, camera, transformation", 
  "motion_elements": ["list", "of", "key", "motion", "elements"],
  "reasoning": "Brief explanation of your choices"
}"""
            
            user_prompt = f"""Please enhance this image-to-video description:

Description: {input_data.description}
Duration: {input_data.duration_seconds} seconds
"""
            
            if input_data.image_description:
                user_prompt += f"Image content: {input_data.image_description}\n"
            
            if input_data.style_preferences:
                user_prompt += f"Style preferences: {input_data.style_preferences}\n"
            
            if input_data.gathered_data:
                user_prompt += f"Additional context: {str(input_data.gathered_data)[:200]}\n"
            
            user_prompt += "\nCreate an enhanced prompt that will animate this image effectively."
            
            # Get LLM response
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(__file__)))
            from llm_service import LLMRequest
            
            request = LLMRequest(
                prompt=user_prompt,
                system_prompt=system_prompt,
                max_tokens=800,
                temperature=0.7
            )
            response = self.llm_service.call_llm(request)
            
            if response and hasattr(response, 'content'):
                content = response.content
                
                # Parse JSON response
                import json
                try:
                    result_data = json.loads(content)
                    
                    return ImageToVideoOutput(
                        enhanced_prompt=result_data.get("enhanced_prompt", ""),
                        animation_type=result_data.get("animation_type", "subtle"),
                        motion_elements=result_data.get("motion_elements", []),
                        success=True
                    )
                    
                except json.JSONDecodeError:
                    self.logger.warning("LLM response was not valid JSON, falling back")
                    return None
            
            return None
            
        except Exception as e:
            self.logger.warning(f"LLM generation failed: {e}")
            return None
    
    def _generate_hardcoded(self, input_data: ImageToVideoInput) -> ImageToVideoOutput:
        """Generate enhanced prompt using hardcoded logic."""
        description = input_data.description.lower()
        
        # Determine animation type based on keywords
        animation_type = "subtle"  # default
        motion_elements = []
        
        for anim_type, info in self.animation_types.items():
            if any(keyword in description for keyword in info["keywords"]):
                animation_type = anim_type
                motion_elements.extend([kw for kw in info["keywords"] if kw in description])
                break
        
        # Build enhanced prompt components
        prompt_parts = []
        
        # Base description
        prompt_parts.append(input_data.description)
        
        # Add animation-specific enhancements
        if animation_type == "subtle":
            prompt_parts.append("Add natural, gentle movements like subtle breathing, soft hair movement, and natural facial micro-expressions.")
        elif animation_type == "dynamic":
            prompt_parts.append("Include active movements and gestures, with natural body language and fluid motion.")
        elif animation_type == "environmental":
            prompt_parts.append("Add environmental effects like gentle wind, atmospheric lighting changes, and natural ambiance.")
        elif animation_type == "camera":
            prompt_parts.append("Use smooth camera movements, subtle zoom or pan effects to enhance the scene dynamically.")
        elif animation_type == "transformation":
            prompt_parts.append("Show gradual transformation or evolution of elements in the scene.")
        
        # Add timing considerations for 8 seconds
        prompt_parts.append(f"Create smooth, natural motion over {input_data.duration_seconds} seconds with realistic pacing.")
        
        # Add style preferences if provided
        if input_data.style_preferences:
            prompt_parts.append(f"Style: {input_data.style_preferences}")
        
        # Add technical quality parameters
        prompt_parts.append("Maintain high visual quality, smooth motion, and natural lighting throughout.")
        
        enhanced_prompt = " ".join(prompt_parts)
        
        # Ensure motion elements list is populated
        if not motion_elements:
            motion_elements = ["natural movement", "smooth transition", "8-second duration"]
        
        return ImageToVideoOutput(
            enhanced_prompt=enhanced_prompt,
            animation_type=animation_type,
            motion_elements=list(set(motion_elements)),  # Remove duplicates
            success=True
        )
    
    def get_animation_suggestions(self, image_description: str) -> Dict[str, list]:
        """
        Get animation suggestions based on image content.
        
        Args:
            image_description: Description of the image content
            
        Returns:
            Dictionary of animation type suggestions
        """
        suggestions = {}
        description_lower = image_description.lower()
        
        for anim_type, info in self.animation_types.items():
            relevant_suggestions = []
            
            if anim_type == "subtle":
                if any(word in description_lower for word in ["person", "face", "portrait", "people"]):
                    relevant_suggestions.extend(["gentle breathing", "natural blinking", "subtle facial expressions"])
                if any(word in description_lower for word in ["hair", "fabric", "clothing"]):
                    relevant_suggestions.extend(["soft hair movement", "fabric sway"])
                    
            elif anim_type == "dynamic":
                if any(word in description_lower for word in ["person", "people", "character"]):
                    relevant_suggestions.extend(["walking", "gesturing", "turning head", "hand movements"])
                if any(word in description_lower for word in ["object", "product", "item"]):
                    relevant_suggestions.extend(["rotation", "interaction", "demonstration"])
                    
            elif anim_type == "environmental":
                if any(word in description_lower for word in ["outdoor", "nature", "landscape"]):
                    relevant_suggestions.extend(["wind effects", "natural lighting", "atmospheric changes"])
                if any(word in description_lower for word in ["water", "ocean", "lake"]):
                    relevant_suggestions.extend(["water movement", "ripples", "reflection"])
                    
            elif anim_type == "camera":
                relevant_suggestions.extend(["smooth zoom in", "gentle pan", "subtle rotation", "depth focus shift"])
                
            elif anim_type == "transformation":
                if any(word in description_lower for word in ["product", "object", "scene"]):
                    relevant_suggestions.extend(["gradual reveal", "morphing", "state change", "assembly"])
            
            if relevant_suggestions:
                suggestions[anim_type] = relevant_suggestions
        
        return suggestions
