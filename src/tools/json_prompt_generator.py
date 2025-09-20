"""
JSON Prompt Generator Tool for the Veo 3 Prompt-Generating Ad Agent.

This tool generates structured JSON prompts directly instead of YAML,
providing better video generation results with FAL.ai Veo3 API.
The JSON format separates visual elements, camera work, lighting, motion, etc.
"""

import re
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

from tools.base_tool import BaseTool
from models import JSONPromptGeneratorInput, JSONPromptGeneratorOutput, JSONPromptSchema, MotionModel, AudioModel
from llm_service import LLMService


class JSONPromptGeneratorTool(BaseTool):
    """
    Tool for generating structured JSON prompts for video generation.
    
    This tool replaces the YAML-based approach with a more effective JSON structure
    that provides clearer instructions to FAL.ai Veo3 API, resulting in better videos.
    """
    
    def __init__(self, llm_service: Optional[LLMService] = None):
        """
        Initialize the JSONPromptGeneratorTool.
        
        Args:
            llm_service: Optional LLM service for enhanced prompt generation
        """
        super().__init__("JSONPromptGeneratorTool")
        self.llm_service = llm_service
        
        # Brand and style mappings for consistency
        self.brand_styles = {
            "nokia": "nostalgic tech aesthetic, durable design, blue-black color scheme",
            "tesla": "sleek futuristic design, minimalist, premium automotive",
            "coca-cola": "classic red branding, nostalgic, refreshing",
            "apple": "minimalist, premium materials, clean design",
            "nike": "dynamic energy, athletic performance, bold graphics"
        }
        
        # Camera movement templates
        self.camera_templates = {
            "product_reveal": "smooth dolly push-in with shallow depth of field",
            "assembly": "overhead tracking shot following assembly sequence",
            "demonstration": "multi-angle coverage with macro detail shots",
            "transformation": "fixed wide angle capturing full transformation",
            "durability": "slow-motion high-speed capture of impact/stress test"
        }
        
        # Motion type mappings
        self.motion_types = {
            "assembly": "step-by-step component assembly",
            "transformation": "object morphing or state change",
            "demonstration": "feature showcase and interaction",
            "logo-to-object": "brand logo materializing into physical product",
            "durability-test": "stress testing with impact visualization"
        }

    def execute(self, inputs: BaseModel) -> BaseModel:
        """
        Execute JSON prompt generation.
        
        Args:
            inputs: JSONPromptGeneratorInput containing description and preferences
            
        Returns:
            JSONPromptGeneratorOutput: Generated JSON prompt and success status
        """
        try:
            # Validate inputs
            if isinstance(inputs, dict):
                inputs = JSONPromptGeneratorInput(**inputs)
            
            self.log_execution_start(inputs)
            
            # Use LLM if available, otherwise fall back to template-based generation
            if self.llm_service:
                json_prompt = self._generate_with_llm(inputs)
            else:
                json_prompt = self._generate_with_templates(inputs)
            
            output = JSONPromptGeneratorOutput(
                json_prompt=json_prompt,
                success=True
            )
            
            self.log_execution_success(output)
            return output
            
        except Exception as e:
            self.logger.error(f"JSON prompt generation failed: {str(e)}")
            return JSONPromptGeneratorOutput(
                json_prompt=self._create_fallback_prompt(inputs.description),
                success=False,
                error_message=str(e)
            )

    def _generate_with_llm(self, inputs: JSONPromptGeneratorInput) -> JSONPromptSchema:
        """
        Generate JSON prompt using LLM service.
        
        Args:
            inputs: Input data including description and preferences
            
        Returns:
            JSONPromptSchema: Generated JSON prompt
        """
        # Prepare context from gathered data
        context_elements = []
        if inputs.gathered_data and 'key_elements' in inputs.gathered_data:
            context_elements = inputs.gathered_data['key_elements'][:5]
        
        # Create LLM prompt for JSON generation
        system_prompt = """You are an expert video production assistant specializing in creating structured JSON prompts for AI video generation. 

CRITICAL: Return ONLY valid JSON. No explanations, no markdown, no additional text.

IMPORTANT FOR AUDIO: Analyze the scene content and generate contextually appropriate audio. For music scenes, specify the actual music genre/style. For product demos, use appropriate background music. For people/performers, match the audio to their activity and setting.

The JSON must have these exact fields:
{
  "description": "Main scene description (detailed, visual)",
  "style": "Visual style keywords (cinematic, nostalgic, etc.)",
  "camera": "Camera setup and movements",
  "lighting": "Lighting setup and mood", 
  "environment": "Environment/setting description",
  "elements": ["key", "visual", "elements"],
  "motion": {"type": "transformation", "details": "motion description"},
  "ending": "How the video concludes",
  "audio": {"voice_over": "none/description", "music": "contextual music type/genre", "sfx": "scene-appropriate sound effects"},
  "text_overlay": "Text overlays or none",
  "format": "16:9",
  "keywords": ["keyword1", "keyword2", "keyword3"]
}

AUDIO EXAMPLES:
- Rapper scene: music: "boom bap hip hop beat", sfx: "mic handling, studio ambiance"
- Product demo: music: "corporate upbeat", sfx: "product interaction sounds"
- Assembly: music: "building tension to completion", sfx: "mechanical assembly sounds"
- Cooking: music: "warm ambient", sfx: "kitchen sounds, sizzling, chopping"

Return ONLY the JSON object. Nothing else."""

        user_prompt = f"""Create a JSON video prompt for: {inputs.description}

Style preferences: {inputs.style_preferences or 'Professional, high-quality'}
Duration: {inputs.duration_seconds} seconds
Context elements: {', '.join(context_elements) if context_elements else 'None'}

Generate a comprehensive JSON prompt that will create an engaging {inputs.duration_seconds}-second video."""

        try:
            from llm_service import LLMRequest
            
            request = LLMRequest(
                prompt=user_prompt,
                system_prompt=system_prompt,
                max_tokens=800,
                temperature=0.7
            )
            
            response = self.llm_service.call_llm(request)
            
            # Clean and parse JSON response
            import json
            import re
            
            content = response.content.strip()
            self.logger.info(f"LLM response length: {len(content)} chars")
            
            # Try to extract JSON from the response if it contains other text
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                self.logger.info("Extracted JSON from LLM response")
            else:
                json_str = content
                self.logger.info("Using full LLM response as JSON")
            
            # Parse JSON response
            try:
                json_data = json.loads(json_str)
            except json.JSONDecodeError as je:
                self.logger.error(f"JSON parse error: {str(je)}")
                self.logger.error(f"Content preview: {content[:200]}...")
                raise je
            
            # Create motion and audio objects
            motion_data = json_data.get('motion', {})
            motion = MotionModel(
                type=motion_data.get('type', 'transformation'),
                details=motion_data.get('details', 'Smooth transformation sequence')
            )
            
            audio_data = json_data.get('audio', {})
            audio = AudioModel(
                voice_over=audio_data.get('voice_over', 'none'),
                music=audio_data.get('music', 'ambient background'),
                sfx=audio_data.get('sfx', 'natural product sounds')
            )
            
            # Create JSON prompt schema
            json_prompt = JSONPromptSchema(
                description=json_data.get('description', inputs.description),
                style=json_data.get('style', 'cinematic, professional'),
                camera=json_data.get('camera', 'smooth tracking shots'),
                lighting=json_data.get('lighting', 'professional studio lighting'),
                environment=json_data.get('environment', 'clean studio setting'),
                elements=json_data.get('elements', ['product', 'branding', 'environment']),
                motion=motion,
                ending=json_data.get('ending', 'Product showcase conclusion'),
                audio=audio,
                text_overlay=json_data.get('text_overlay', 'none'),
                format=json_data.get('format', '16:9'),
                keywords=json_data.get('keywords', ['product', 'professional', 'cinematic'])
            )
            
            self.logger.info("LLM-generated JSON prompt created successfully")
            return json_prompt
            
        except Exception as e:
            self.logger.error(f"LLM JSON generation failed: {str(e)}")
            # Fall back to template-based generation
            return self._generate_with_templates(inputs)

    def _generate_with_templates(self, inputs: JSONPromptGeneratorInput) -> JSONPromptSchema:
        """
        Generate JSON prompt using template-based approach.
        
        Args:
            inputs: Input data
            
        Returns:
            JSONPromptSchema: Template-based JSON prompt
        """
        # Analyze description for brand and action type
        analysis = self._analyze_description(inputs.description)
        
        # Build JSON prompt using templates
        description = self._build_description(inputs.description, analysis)
        style = self._build_style(analysis, inputs.style_preferences)
        camera = self._build_camera_setup(analysis)
        lighting = self._build_lighting(analysis)
        environment = self._build_environment(analysis)
        elements = self._build_elements(analysis, inputs.gathered_data)
        motion = self._build_motion(analysis)
        ending = self._build_ending(analysis)
        audio = self._build_audio(analysis)
        keywords = self._build_keywords(analysis, inputs.gathered_data)
        
        json_prompt = JSONPromptSchema(
            description=description,
            style=style,
            camera=camera,
            lighting=lighting,
            environment=environment,
            elements=elements,
            motion=motion,
            ending=ending,
            audio=audio,
            text_overlay="none",
            format="16:9",
            keywords=keywords
        )
        
        self.logger.info("Template-based JSON prompt generated successfully")
        return json_prompt

    def _analyze_description(self, description: str) -> Dict[str, Any]:
        """Analyze description to extract key information."""
        description_lower = description.lower()
        
        # Detect brand
        brand = "generic"
        for brand_name in self.brand_styles.keys():
            if brand_name in description_lower:
                brand = brand_name
                break
        
        # Detect action type
        action_type = "demonstration"
        if any(word in description_lower for word in ["assembly", "build", "construct"]):
            action_type = "assembly"
        elif any(word in description_lower for word in ["transform", "change", "morph"]):
            action_type = "transformation"
        elif any(word in description_lower for word in ["strength", "durable", "tough", "impact"]):
            action_type = "durability-test"
        elif any(word in description_lower for word in ["logo", "brand", "reveal"]):
            action_type = "logo-to-object"
        
        return {
            "brand": brand,
            "action_type": action_type,
            "description_lower": description_lower
        }

    def _build_description(self, original_description: str, analysis: Dict[str, Any]) -> str:
        """Build enhanced main description."""
        brand = analysis["brand"]
        action_type = analysis["action_type"]
        
        if brand != "generic" and brand in self.brand_styles:
            brand_style = self.brand_styles[brand]
            return f"{original_description}. {brand_style} aesthetic with professional cinematography."
        else:
            return f"{original_description}. Professional product showcase with cinematic quality."

    def _build_style(self, analysis: Dict[str, Any], style_preferences: Optional[str]) -> str:
        """Build style description."""
        if style_preferences:
            return f"cinematic, professional, {style_preferences}"
        
        brand = analysis["brand"]
        if brand in self.brand_styles:
            return f"cinematic, professional, {self.brand_styles[brand]}"
        
        return "cinematic, professional, high-quality commercial"

    def _build_camera_setup(self, analysis: Dict[str, Any]) -> str:
        """Build camera setup description."""
        action_type = analysis["action_type"]
        
        if action_type in self.camera_templates:
            return self.camera_templates[action_type]
        
        return "smooth dolly movements with professional framing"

    def _build_lighting(self, analysis: Dict[str, Any]) -> str:
        """Build lighting description."""
        return "professional studio lighting with soft key light and subtle rim lighting"

    def _build_environment(self, analysis: Dict[str, Any]) -> str:
        """Build environment description."""
        action_type = analysis["action_type"]
        
        environments = {
            "assembly": "clean workshop or studio space with organized tools",
            "transformation": "minimal studio backdrop with controlled lighting",
            "demonstration": "professional product showcase environment",
            "durability-test": "industrial testing environment",
            "logo-to-object": "clean white studio backdrop"
        }
        
        return environments.get(action_type, "professional studio environment")

    def _build_elements(self, analysis: Dict[str, Any], gathered_data: Optional[Dict[str, Any]]) -> List[str]:
        """Build key visual elements list."""
        elements = []
        
        # Add elements from gathered data
        if gathered_data:
            if 'key_elements' in gathered_data:
                elements.extend(gathered_data['key_elements'][:3])
            if 'assembled_elements' in gathered_data:
                elements.extend(gathered_data['assembled_elements'][:2])
        
        # Ensure we have at least some elements
        if not elements:
            elements = ["main product", "branding elements", "professional environment"]
        
        return elements[:6]  # Limit to 6 elements

    def _build_motion(self, analysis: Dict[str, Any]) -> MotionModel:
        """Build motion description."""
        action_type = analysis["action_type"]
        
        motion_details = {
            "assembly": "Step-by-step assembly sequence with smooth component integration",
            "transformation": "Fluid transformation from one state to another",
            "demonstration": "Product feature showcase with dynamic reveals",
            "durability-test": "Impact and stress testing with slow-motion capture",
            "logo-to-object": "Brand logo materializing into physical product form"
        }
        
        return MotionModel(
            type=action_type,
            details=motion_details.get(action_type, "Smooth product showcase sequence")
        )

    def _build_ending(self, analysis: Dict[str, Any]) -> str:
        """Build ending description."""
        return "Final product reveal with brand logo, fade to professional conclusion"

    def _build_audio(self, analysis: Dict[str, Any]) -> AudioModel:
        """Build audio description with context awareness."""
        action_type = analysis["action_type"]
        description_lower = analysis["description_lower"]
        
        # Context-aware audio generation based on scene content
        music = "ambient background"
        sfx = "natural sound effects and ambient audio"
        
        # Music scene detection
        if any(word in description_lower for word in ["rapper", "hip hop", "rap", "beat", "music", "musician", "artist"]):
            if "boom bap" in description_lower or "hip hop" in description_lower:
                music = "boom bap hip hop beat"
                sfx = "studio ambiance, microphone handling, vinyl crackle"
            elif "jazz" in description_lower:
                music = "smooth jazz background"
                sfx = "jazz club ambiance, instruments"
            elif "rock" in description_lower:
                music = "rock instrumental background"
                sfx = "electric guitar ambiance, amp buzz"
            else:
                music = "rhythmic background beat"
                sfx = "studio atmosphere, music production sounds"
        
        # Cooking/kitchen scenes
        elif any(word in description_lower for word in ["cooking", "kitchen", "chef", "recipe", "food"]):
            music = "warm ambient cooking show style"
            sfx = "kitchen sounds, sizzling, chopping, utensil clinking"
        
        # Sports/fitness scenes
        elif any(word in description_lower for word in ["workout", "gym", "sports", "training", "fitness"]):
            music = "energetic upbeat motivational"
            sfx = "gym ambiance, weights, breathing, sneaker squeaks"
        
        # Nature/outdoor scenes
        elif any(word in description_lower for word in ["nature", "forest", "beach", "mountain", "outdoor"]):
            music = "natural ambient atmospheric"
            sfx = "wind, water, birds, natural environment sounds"
        
        # Tech/corporate scenes
        elif any(word in description_lower for word in ["office", "business", "corporate", "tech", "computer"]):
            music = "professional corporate background"
            sfx = "keyboard typing, mouse clicks, office ambiance"
        
        # Use action-type templates as fallback
        else:
            audio_templates = {
                "assembly": {
                    "sfx": "assembly sounds, tool usage, mechanical clicks",
                    "music": "upbeat building tension to triumphant resolution"
                },
                "transformation": {
                    "sfx": "transformation whooshes, morphing sounds",
                    "music": "ambient build with dramatic crescendo"
                },
                "demonstration": {
                    "sfx": "product interaction sounds, interface beeps",
                    "music": "professional corporate background"
                },
                "durability-test": {
                    "sfx": "impact sounds, stress testing, mechanical sounds",
                    "music": "dramatic tension building to resolution"
                }
            }
            
            template = audio_templates.get(action_type, {
                "sfx": "natural product sounds and interactions",
                "music": "professional background ambient"
            })
            
            music = template["music"]
            sfx = template["sfx"]
        
        return AudioModel(
            voice_over="none",
            music=music,
            sfx=sfx
        )

    def _build_keywords(self, analysis: Dict[str, Any], gathered_data: Optional[Dict[str, Any]]) -> List[str]:
        """Build keywords list."""
        keywords = ["cinematic", "professional", "commercial"]
        
        # Add brand if detected
        if analysis["brand"] != "generic":
            keywords.append(analysis["brand"])
        
        # Add action type
        keywords.append(analysis["action_type"])
        
        # Add keywords from gathered data
        if gathered_data and 'keywords' in gathered_data:
            keywords.extend(gathered_data['keywords'][:3])
        
        return list(set(keywords))[:8]  # Remove duplicates and limit to 8

    def _create_fallback_prompt(self, description: str) -> JSONPromptSchema:
        """Create a basic fallback prompt if generation fails."""
        return JSONPromptSchema(
            description=f"{description}. Professional product showcase with cinematic quality.",
            style="cinematic, professional, high-quality",
            camera="smooth dolly movements with professional framing",
            lighting="professional studio lighting",
            environment="clean studio environment",
            elements=["main product", "professional environment", "branding"],
            motion=MotionModel(
                type="demonstration",
                details="Professional product showcase sequence"
            ),
            ending="Final product reveal with fade to conclusion",
            audio=AudioModel(
                voice_over="none",
                music="professional background ambient",
                sfx="natural product interactions"
            ),
            text_overlay="none",
            format="16:9",
            keywords=["cinematic", "professional", "commercial", "product"]
        )
