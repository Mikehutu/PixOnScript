"""
Metadata Generator Tool for the Veo 3 Prompt-Generating Ad Agent.

This tool transforms natural language descriptions and gathered data into
structured metadata that forms the foundation of the YAML prompt. It analyzes
user input and extracted information to generate appropriate metadata fields
including style, scene setup, and visual elements using LLM enhancement.
"""

import re
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

from tools.base_tool import BaseTool
from models import MetadataGeneratorInput, MetadataGeneratorOutput, MetadataModel
from llm_service import LLMService


class MetadataGeneratorTool(BaseTool):
    """
    Tool for generating structured metadata from natural language descriptions.
    
    This tool processes user descriptions and gathered data to create the metadata
    section of YAML prompts. It extracts key information about style, setting,
    camera work, and visual elements to ensure comprehensive prompt generation.
    """
    
    def __init__(self, llm_service: Optional[LLMService] = None):
        """
        Initialize the MetadataGeneratorTool.
        
        Args:
            llm_service: Optional LLM service for enhanced prompt generation
        """
        super().__init__("MetadataGeneratorTool")
        self.llm_service = llm_service
        
        # Style mapping for common terms
        self.style_mappings = {
            "professional": "professional lighting, high contrast, corporate",
            "modern": "modern, clean aesthetic, minimalist, contemporary",
            "elegant": "elegant, sophisticated, refined lighting, premium",
            "dynamic": "dynamic movement, energetic pacing, vibrant",
            "clean": "clean, bright lighting, crisp details",
            "cinematic": "cinematic, film-grade quality, dramatic lighting",
            "casual": "casual, natural lighting, relaxed atmosphere",
            "luxury": "luxury, premium materials, sophisticated lighting",
            "tech": "high-tech, futuristic, sleek design",
            "artistic": "artistic, creative composition, unique angles"
        }
        
        # Generic brand style patterns (can be expanded dynamically)
        self.brand_styles = {
            # Furniture/Home
            "ikea": "clean, Scandinavian aesthetic, bright natural lighting, minimalist",
            "wayfair": "home-focused, cozy atmosphere, lifestyle oriented",
            
            # Technology
            "tesla": "futuristic, sleek design, high-tech ambiance, premium feel",
            "apple": "minimalist, premium materials, clean lines, sophisticated",
            "samsung": "modern tech, vibrant displays, innovative features",
            "sony": "entertainment focused, high quality, professional grade",
            
            # Sports/Fashion
            "nike": "dynamic, energetic, bold aesthetics, athletic environment",
            "adidas": "sporty, performance oriented, active lifestyle",
            
            # General categories
            "furniture": "home environment, natural lighting, lifestyle focused",
            "electronics": "tech environment, clean setup, feature focused",
            "automotive": "showroom quality, professional lighting, performance focused",
            "fashion": "stylish, trend-focused, lifestyle oriented",
            "food": "appetizing, warm lighting, fresh and natural"
        }
    
    def execute(self, inputs: MetadataGeneratorInput) -> MetadataGeneratorOutput:
        """
        Generate metadata from description and gathered data.
        
        Args:
            inputs: MetadataGeneratorInput containing description and optional data
            
        Returns:
            MetadataGeneratorOutput: Generated metadata and success status
        """
        try:
            # Validate inputs
            if isinstance(inputs, dict):
                inputs = MetadataGeneratorInput(**inputs)
            
            self.log_execution_start(inputs)
            
            # Use LLM if available, otherwise fall back to hardcoded logic
            if self.llm_service:
                metadata = self._generate_metadata_with_llm(inputs)
            else:
                # Extract key information from description
                analysis = self._analyze_description(inputs.description)
                
                # Generate metadata components using hardcoded logic
                metadata = self._generate_metadata(
                    description=inputs.description,
                    analysis=analysis,
                    style_preferences=inputs.style_preferences,
                    gathered_data=inputs.gathered_data
                )
            
            output = MetadataGeneratorOutput(
                metadata=metadata,
                success=True
            )
            
            self.log_execution_success(output)
            return output
            
        except Exception as e:
            error_response = self.handle_error(e, {"description": inputs.description if 'inputs' in locals() else "unknown"})
            return MetadataGeneratorOutput(
                metadata=MetadataModel(
                    prompt_name="Error in generation",
                    room_description="Unable to generate",
                    camera_setup="Unable to generate"
                ),
                **error_response
            )
    
    def _analyze_description(self, description: str) -> Dict[str, Any]:
        """
        Analyze the natural language description to extract key components.
        
        Args:
            description: User's natural language description
            
        Returns:
            Dictionary containing analyzed components
        """
        description_lower = description.lower()
        
        analysis = {
            "brand": self._extract_brand(description_lower),
            "product_type": self._extract_product_type(description_lower),
            "action_type": self._extract_action_type(description_lower),
            "setting": self._extract_setting(description_lower),
            "style_hints": self._extract_style_hints(description_lower),
            "visual_elements": self._extract_visual_elements(description_lower)
        }
        
        self.logger.info("Description analysis completed", analysis=analysis)
        return analysis
    
    def _extract_brand(self, description: str) -> Optional[str]:
        """Extract brand name from description dynamically."""
        # First check for explicit brand mentions
        known_brands = [
            "ikea", "tesla", "apple", "nike", "adidas", "amazon", "google", 
            "microsoft", "samsung", "sony", "lg", "dell", "hp", "lenovo",
            "coca-cola", "pepsi", "mcdonalds", "starbucks", "target", "walmart"
        ]
        
        for brand in known_brands:
            if brand in description:
                return brand.upper()
        
        # If no specific brand found, try to infer from context
        if any(word in description for word in ["furniture", "assembly", "flat pack"]):
            return "FURNITURE BRAND"
        elif any(word in description for word in ["phone", "smartphone", "tablet", "laptop"]):
            return "TECH BRAND"
        elif any(word in description for word in ["car", "vehicle", "automotive"]):
            return "AUTO BRAND"
        elif any(word in description for word in ["shoes", "clothing", "apparel"]):
            return "FASHION BRAND"
        
        return None
    
    def _extract_product_type(self, description: str) -> Optional[str]:
        """Extract product type from description."""
        product_types = {
            "furniture": ["furniture", "chair", "table", "bookshelf", "desk", "cabinet"],
            "electronics": ["phone", "laptop", "computer", "device", "gadget"],
            "automotive": ["car", "vehicle", "tesla", "automobile"],
            "clothing": ["shoes", "shirt", "jacket", "apparel"],
            "home": ["appliance", "kitchen", "bathroom", "home"]
        }
        
        for category, keywords in product_types.items():
            for keyword in keywords:
                if keyword in description:
                    return category
        
        return None
    
    def _extract_action_type(self, description: str) -> str:
        """Extract the main action being performed."""
        action_keywords = {
            "assembly": ["assemble", "build", "construct", "put together"],
            "unboxing": ["unbox", "open", "reveal", "unwrap"],
            "demonstration": ["demonstrate", "show", "present", "feature"],
            "installation": ["install", "set up", "configure"],
            "usage": ["use", "operate", "function", "work"]
        }
        
        for action, keywords in action_keywords.items():
            for keyword in keywords:
                if keyword in description:
                    return action
        
        return "demonstration"  # Default action
    
    def _extract_setting(self, description: str) -> str:
        """Extract or infer the setting/environment."""
        setting_keywords = {
            "living room": ["living room", "lounge", "family room"],
            "office": ["office", "workspace", "desk", "professional"],
            "kitchen": ["kitchen", "cooking", "dining"],
            "bedroom": ["bedroom", "sleep", "bed"],
            "studio": ["studio", "photo", "shoot", "production"],
            "garage": ["garage", "workshop", "tools"],
            "outdoor": ["outdoor", "outside", "garden", "patio"]
        }
        
        for setting, keywords in setting_keywords.items():
            for keyword in keywords:
                if keyword in description:
                    return setting
        
        return "modern, well-lit room"  # Default setting
    
    def _extract_style_hints(self, description: str) -> List[str]:
        """Extract style-related hints from description."""
        style_hints = []
        
        for style, mapping in self.style_mappings.items():
            if style in description:
                style_hints.append(mapping)
        
        return style_hints
    
    def _extract_visual_elements(self, description: str) -> List[str]:
        """Extract visual elements mentioned in description."""
        elements = []
        
        # Common visual elements
        element_keywords = [
            "box", "package", "parts", "instructions", "tools", "hands",
            "product", "materials", "components", "assembly", "pieces"
        ]
        
        for keyword in element_keywords:
            if keyword in description:
                elements.append(keyword.title())
        
        return elements
    
    def _generate_metadata(self, description: str, analysis: Dict[str, Any], 
                          style_preferences: Optional[str], 
                          gathered_data: Optional[Dict[str, Any]]) -> MetadataModel:
        """
        Generate the complete metadata structure.
        
        Args:
            description: Original user description
            analysis: Analyzed components from description
            style_preferences: Optional style preferences
            gathered_data: Optional data from DataGatheringTool
            
        Returns:
            MetadataModel: Complete metadata structure
        """
        # Generate prompt name
        brand = analysis.get("brand", "Product")
        action = analysis.get("action_type", "demonstration").title()
        prompt_name = f"{brand} {action}"
        
        # Generate base style
        base_style = self._generate_base_style(analysis, style_preferences)
        
        # Generate room description
        room_description = self._generate_room_description(analysis, description)
        
        # Generate camera setup
        camera_setup = self._generate_camera_setup(analysis)
        
        # Generate key elements
        key_elements = self._generate_key_elements(analysis, gathered_data)
        
        # Generate assembled elements
        assembled_elements = self._generate_assembled_elements(analysis, gathered_data)
        
        # Generate negative prompts
        negative_prompts = self._generate_negative_prompts(analysis)
        
        return MetadataModel(
            prompt_name=prompt_name,
            base_style=base_style,
            aspect_ratio="16:9",  # Default, can be made configurable
            room_description=room_description,
            camera_setup=camera_setup,
            key_elements=key_elements,
            assembled_elements=assembled_elements,
            negative_prompts=negative_prompts
        )
    
    def _generate_base_style(self, analysis: Dict[str, Any], 
                           style_preferences: Optional[str]) -> str:
        """Generate the base style string."""
        styles = ["cinematic", "photorealistic", "4K"]
        
        # Add brand-specific styles
        brand = analysis.get("brand") or ""
        brand_lower = brand.lower() if brand else ""
        if brand_lower and brand_lower in self.brand_styles:
            styles.append(self.brand_styles[brand_lower])
        
        # Add style hints from description
        if analysis.get("style_hints"):
            styles.extend(analysis["style_hints"])
        
        # Add user preferences
        if style_preferences:
            styles.append(style_preferences)
        
        return ", ".join(styles)
    
    def _generate_room_description(self, analysis: Dict[str, Any], description: str) -> str:
        """Generate room/setting description."""
        setting = analysis.get("setting", "modern, well-lit room")
        product_type = analysis.get("product_type")
        
        if product_type == "furniture":
            return f"{setting} with wooden floors and clean surfaces"
        elif product_type == "electronics":
            return f"Modern {setting} with clean, professional lighting"
        elif product_type == "automotive":
            return "Clean showroom or garage with professional lighting"
        else:
            return f"{setting} with optimal lighting and clean background"
    
    def _generate_camera_setup(self, analysis: Dict[str, Any]) -> str:
        """Generate camera setup description."""
        action_type = analysis.get("action_type", "demonstration")
        
        camera_setups = {
            "assembly": "Smooth camera movements focusing on assembly details, starting wide and moving to close-ups",
            "unboxing": "Static camera with focus on reveal moments, smooth transitions between angles",
            "demonstration": "Dynamic camera work showcasing product features with professional framing",
            "installation": "Step-by-step camera angles showing installation process clearly",
            "usage": "Fluid camera movements following product usage with clear detail shots"
        }
        
        return camera_setups.get(action_type, "Professional camera work with smooth movements and clear detail shots")
    
    def _generate_key_elements(self, analysis: Dict[str, Any], 
                             gathered_data: Optional[Dict[str, Any]]) -> List[str]:
        """Generate key visual elements list."""
        elements = analysis.get("visual_elements", [])
        
        # Add elements from gathered data
        if gathered_data and "key_elements" in gathered_data:
            elements.extend(gathered_data["key_elements"])
        
        # Add product-specific elements
        product_type = analysis.get("product_type")
        if product_type == "furniture":
            elements.extend(["Assembly instructions", "Wooden parts", "Hardware", "Tools"])
        elif product_type == "electronics":
            elements.extend(["Product box", "Device", "Accessories", "Documentation"])
        
        # Remove duplicates while preserving order
        return list(dict.fromkeys(elements))
    
    def _generate_assembled_elements(self, analysis: Dict[str, Any], 
                                   gathered_data: Optional[Dict[str, Any]]) -> List[str]:
        """Generate assembled/final elements list."""
        elements = []
        
        # Add elements from gathered data
        if gathered_data and "assembled_elements" in gathered_data:
            elements.extend(gathered_data["assembled_elements"])
        
        # Add product-specific assembled elements
        product_type = analysis.get("product_type")
        action_type = analysis.get("action_type")
        
        if action_type == "assembly":
            elements.extend(["Completed product", "Person assembling", "Final result"])
        elif action_type == "demonstration":
            elements.extend(["Product in use", "User interaction", "Final showcase"])
        
        return list(dict.fromkeys(elements))
    
    def _generate_negative_prompts(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate negative prompts to exclude unwanted elements."""
        negative_prompts = [
            "Blurry footage",
            "Poor lighting", 
            "Cluttered background",
            "Shaky camera",
            "Low quality"
        ]
        
        product_type = analysis.get("product_type")
        if product_type == "furniture":
            negative_prompts.extend(["Damaged furniture", "Messy workspace"])
        elif product_type == "electronics":
            negative_prompts.extend(["Damaged devices", "Tangled cables"])
        
        return negative_prompts
    
    def _generate_metadata_with_llm(self, inputs: MetadataGeneratorInput) -> MetadataModel:
        """
        Generate metadata using LLM service for enhanced quality.
        
        Args:
            inputs: MetadataGeneratorInput containing description and data
            
        Returns:
            MetadataModel with LLM-generated metadata
        """
        try:
            # First enhance the description
            product_context = None
            if inputs.gathered_data and hasattr(inputs.gathered_data, 'extracted_elements'):
                product_context = ", ".join(inputs.gathered_data.extracted_elements[:3])
            
            enhanced_description = self.llm_service.enhance_video_description(
                inputs.description, 
                product_context
            )
            
            # Generate metadata elements
            metadata_elements = self.llm_service.generate_metadata_elements(
                enhanced_description,
                inputs.style_preferences or ""
            )
            
            # Extract brand and product info for prompt name
            analysis = self._analyze_description(inputs.description)
            brand = analysis.get("brand", "Brand")
            action = analysis.get("action_type", "Product Demo")
            
            # Create MetadataModel
            metadata = MetadataModel(
                prompt_name=f"{brand} {action}",
                base_style=metadata_elements.get("base_style", "cinematic, photorealistic, 4K"),
                aspect_ratio="16:9",  # Default aspect ratio - can be made configurable later
                room_description=metadata_elements.get("room_description", "Modern, well-lit space"),
                camera_setup=metadata_elements.get("camera_setup", "Dynamic camera movements"),
                key_elements=metadata_elements.get("key_elements", ["product", "environment"]),
                assembled_elements=metadata_elements.get("assembled_elements", ["final result"]),
                negative_prompts=metadata_elements.get("negative_prompts", ["poor quality", "blurry"])
            )
            
            self.logger.info("LLM-generated metadata created successfully")
            return metadata
            
        except Exception as e:
            self.logger.error(f"LLM metadata generation failed: {e}")
            # Fall back to hardcoded generation
            analysis = self._analyze_description(inputs.description)
            return self._generate_metadata(
                description=inputs.description,
                analysis=analysis,
                style_preferences=inputs.style_preferences,
                gathered_data=inputs.gathered_data
            )
