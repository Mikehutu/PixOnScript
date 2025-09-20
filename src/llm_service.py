"""
LLM Service for the Veo 3 Prompt-Generating Ad Agent.

This service handles LLM interactions using OpenRouter API to enhance user prompts,
generate metadata, and create structured content for video generation.
"""

import json
import logging
from typing import Dict, Any, Optional, List, Union
import requests
from pydantic import BaseModel, Field


class LLMRequest(BaseModel):
    """Request model for LLM calls."""
    prompt: str = Field(..., description="The prompt to send to the LLM")
    system_prompt: Optional[str] = Field(None, description="System prompt for context")
    max_tokens: int = Field(default=1000, description="Maximum tokens in response")
    temperature: float = Field(default=0.7, description="Response creativity level")


class TokenUsage(BaseModel):
    """Token usage statistics from LLM API."""
    prompt_tokens: Optional[int] = Field(None, description="Tokens used in the prompt")
    completion_tokens: Optional[int] = Field(None, description="Tokens used in the completion")
    total_tokens: Optional[int] = Field(None, description="Total tokens used")
    prompt_tokens_details: Optional[Union[int, Dict[str, Any]]] = Field(None, description="Detailed prompt token breakdown")
    completion_tokens_details: Optional[Union[int, Dict[str, Any]]] = Field(None, description="Detailed completion token breakdown")


class LLMResponse(BaseModel):
    """Response model for LLM calls."""
    content: str = Field(..., description="Generated content from LLM")
    usage: TokenUsage = Field(default_factory=TokenUsage, description="Token usage statistics")
    model: str = Field(..., description="Model used for generation")


class LLMService:
    """
    Service for interacting with LLMs via OpenRouter API.
    
    This service provides structured LLM interactions for prompt enhancement,
    metadata generation, and timeline creation within the 8-second video constraint.
    """
    
    def __init__(self, api_key: str, model: str = "anthropic/claude-3.5-sonnet"):
        """
        Initialize the LLM service.
        
        Args:
            api_key: OpenRouter API key
            model: LLM model to use (default: Claude 3.5 Sonnet)
        """
        self.api_key = api_key
        self.model = model
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.logger = logging.getLogger(__name__)
        
        # Check if API key is provided
        if not api_key or api_key.strip() == "":
            self.logger.warning("OpenRouter API key not provided - LLM features will be disabled")
            self.api_enabled = False
        else:
            self.api_enabled = True
        
        # Headers for OpenRouter API
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/veo3-automation",
            "X-Title": "Veo 3 Prompt Generator"
        }
    
    def call_llm(self, request: LLMRequest) -> LLMResponse:
        """
        Make a call to the LLM via OpenRouter API.
        
        Args:
            request: LLMRequest object with prompt and parameters
            
        Returns:
            LLMResponse object with generated content
            
        Raises:
            Exception: If API call fails or API key not available
        """
        # Check if API is enabled
        if not self.api_enabled:
            raise Exception("LLM API is disabled - OpenRouter API key not provided")
        
        try:
            # Prepare messages
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.append({"role": "user", "content": request.prompt})
            
            # Prepare payload
            payload = {
                "model": self.model,
                "messages": messages,
                "max_tokens": request.max_tokens,
                "temperature": request.temperature
            }
            
            self.logger.debug(f"Calling LLM with model: {self.model}")
            
            # Make API call
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            response.raise_for_status()
            
            # Parse response
            response_data = response.json()
            
            if 'choices' not in response_data or not response_data['choices']:
                raise Exception("No response from LLM")
            
            content = response_data['choices'][0]['message']['content']
            usage_data = response_data.get('usage', {})
            
            # Create TokenUsage object with proper handling of optional fields
            usage = TokenUsage(
                prompt_tokens=usage_data.get('prompt_tokens'),
                completion_tokens=usage_data.get('completion_tokens'),
                total_tokens=usage_data.get('total_tokens'),
                prompt_tokens_details=usage_data.get('prompt_tokens_details'),
                completion_tokens_details=usage_data.get('completion_tokens_details')
            )
            
            self.logger.info(f"LLM call successful. Tokens used: {usage.total_tokens or 0}")
            
            return LLMResponse(
                content=content,
                usage=usage,
                model=self.model
            )
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"API request failed: {str(e)}")
            raise Exception(f"LLM API call failed: {str(e)}")
        except Exception as e:
            self.logger.error(f"LLM call failed: {str(e)}")
            raise
    
    def enhance_video_description(self, user_description: str, product_context: Optional[str] = None) -> str:
        """
        Enhance a user's video description for better prompt generation.
        
        Args:
            user_description: Original user description
            product_context: Optional product context from web search
            
        Returns:
            Enhanced description with more detail and structure
        """
        system_prompt = """You are an expert video production assistant specializing in 8-second promotional videos. 
Your task is to enhance user descriptions into detailed, visual, and production-ready descriptions that will create compelling video prompts.

Focus on:
- Visual clarity and specificity
- 8-second timeline considerations
- Professional video production elements
- Brand-appropriate styling
- Clear action sequences

Keep the enhanced description concise but detailed enough for video generation."""

        context_section = f"\n\nProduct Context: {product_context}" if product_context else ""
        
        prompt = f"""Enhance this video description for an 8-second promotional video:

Original Description: {user_description}{context_section}

Provide an enhanced description that includes:
1. Clear visual elements and styling
2. Specific camera movements and angles
3. Key moments that fit within 8 seconds
4. Professional production qualities
5. Brand-appropriate atmosphere

Enhanced Description:"""

        request = LLMRequest(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=500,
            temperature=0.7
        )
        
        response = self.call_llm(request)
        return response.content.strip()
    
    def generate_metadata_elements(self, description: str, style_preferences: str = "") -> Dict[str, Any]:
        """
        Generate metadata elements from description using LLM.
        
        Args:
            description: Enhanced video description
            style_preferences: User style preferences
            
        Returns:
            Dictionary with metadata elements
        """
        system_prompt = """You are a video metadata specialist. Generate structured metadata for video production based on descriptions.
Return ONLY a valid JSON object with these exact keys:
- room_description: Physical setting description
- camera_setup: Camera movement and angle instructions
- key_elements: Array of initial visual elements (3-5 items)
- assembled_elements: Array of final/assembled elements (3-5 items)
- negative_prompts: Array of elements to avoid (3-4 items)
- base_style: Professional style description"""

        prompt = f"""Generate video metadata for this description:

Description: {description}
Style Preferences: {style_preferences or "Professional, high-quality"}

Generate metadata optimized for an 8-second video timeline. Focus on clear, actionable elements that translate well to video generation.

JSON Response:"""

        request = LLMRequest(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=600,
            temperature=0.6
        )
        
        response = self.call_llm(request)
        
        try:
            # Extract JSON from response
            content = response.content.strip()
            if content.startswith('```json'):
                content = content[7:]
            if content.endswith('```'):
                content = content[:-3]
            
            return json.loads(content.strip())
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse LLM JSON response: {e}")
            # Return fallback metadata
            return {
                "room_description": "Modern, well-lit space with clean aesthetic",
                "camera_setup": "Smooth camera movements with dynamic angles",
                "key_elements": ["product", "environment", "lighting"],
                "assembled_elements": ["final product", "satisfied user", "brand appeal"],
                "negative_prompts": ["blurry footage", "poor lighting", "cluttered background"],
                "base_style": "cinematic, photorealistic, professional"
            }
    
    def generate_timeline_sequence(self, description: str, metadata: Dict[str, Any], duration: int = 8) -> List[Dict[str, Any]]:
        """
        Generate timeline sequence using LLM.
        
        Args:
            description: Video description
            metadata: Generated metadata
            duration: Video duration in seconds (default 8)
            
        Returns:
            List of timeline steps
        """
        system_prompt = f"""You are a video timeline specialist. Create precise {duration}-second video sequences.
Return ONLY a valid JSON array where each item has these exact keys:
- sequence: Integer sequence number (1, 2, 3, etc.)
- timestamp: String format "00:00-00:02" for timing
- action: Detailed visual action description
- audio: Audio/sound description

Ensure timestamps don't overlap and total exactly {duration} seconds."""

        elements_text = ", ".join(metadata.get('key_elements', []))
        
        prompt = f"""Create a {duration}-second video timeline for:

Description: {description}
Key Elements: {elements_text}
Camera Setup: {metadata.get('camera_setup', 'Dynamic camera work')}

Create 3-4 sequences that tell a complete story within {duration} seconds. Make each moment impactful and visually compelling.

JSON Array:"""

        request = LLMRequest(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=800,
            temperature=0.6
        )
        
        response = self.call_llm(request)
        
        try:
            # Extract JSON from response
            content = response.content.strip()
            if content.startswith('```json'):
                content = content[7:]
            if content.endswith('```'):
                content = content[:-3]
            
            return json.loads(content.strip())
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse LLM timeline JSON: {e}")
            # Return fallback timeline
            sequence_duration = duration // 4
            return [
                {
                    "sequence": 1,
                    "timestamp": f"00:00-00:0{sequence_duration}",
                    "action": "Opening scene with product introduction",
                    "audio": "Ambient sound with subtle brand audio"
                },
                {
                    "sequence": 2,
                    "timestamp": f"00:0{sequence_duration}-00:0{sequence_duration*2}",
                    "action": "Product demonstration or key feature highlight",
                    "audio": "Focused interaction sounds"
                },
                {
                    "sequence": 3,
                    "timestamp": f"00:0{sequence_duration*2}-00:0{sequence_duration*3}",
                    "action": "Dynamic product usage or assembly",
                    "audio": "Active engagement sounds"
                },
                {
                    "sequence": 4,
                    "timestamp": f"00:0{sequence_duration*3}-00:0{duration}",
                    "action": "Final result with brand satisfaction",
                    "audio": "Resolution sound with brand audio cue"
                }
            ]
