"""
Image Editing Tool for Veo 3 Automation System

This tool provides comprehensive image editing and creation capabilities using FAL.ai's
Nano Banana API. It integrates seamlessly with the existing tool architecture and
supports both image editing and text-to-image generation workflows.

Features:
- Edit existing images with natural language prompts
- Create new images from text descriptions
- Format optimization for Veo3 compatibility
- Prompt enhancement for better results
- Integration with the video generation workflow
"""

import logging
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from tools.base_tool import BaseTool
from image_editing_service import (
    FALImageEditingService, 
    ImageEditRequest, 
    ImageCreationRequest,
    ImageEditResponse
)


class ImageEditingToolInput(BaseModel):
    """Input model for the Image Editing Tool."""
    operation: str = Field(..., description="Type of operation: 'edit' or 'create'")
    prompt: str = Field(..., description="Natural language prompt for the operation")
    image_urls: List[str] = Field(default=[], description="List of image URLs for editing (required for 'edit' operation)")
    editing_intent: str = Field(default="enhance", description="Intent: enhance, transform, style, product, brand, cinematic")
    num_images: int = Field(default=1, description="Number of images to generate", ge=1, le=4)
    output_format: str = Field(default="jpeg", description="Output format: jpeg or png")
    prepare_for_veo3: bool = Field(default=True, description="Whether to prepare results for Veo3 integration")


class ImageEditingToolOutput(BaseModel):
    """Output model for the Image Editing Tool."""
    success: bool = Field(..., description="Whether the operation was successful")
    operation_type: str = Field(..., description="Type of operation performed")
    images: List[Dict[str, Any]] = Field(default=[], description="Generated/edited images")
    description: str = Field(..., description="Description of the results")
    enhanced_prompt: str = Field(..., description="The enhanced prompt that was used")
    veo3_ready: List[Dict[str, Any]] = Field(default=[], description="Images prepared for Veo3 workflow")
    request_id: str = Field(..., description="Unique request identifier")
    metadata: Dict[str, Any] = Field(default={}, description="Additional metadata")


class ImageEditingTool(BaseTool):
    """
    Tool for editing and creating images using FAL.ai Nano Banana API.
    
    This tool extends the base tool architecture to provide comprehensive
    image manipulation capabilities that integrate with the Veo3 video
    generation workflow.
    
    Capabilities:
    - Edit existing images with natural language prompts
    - Create new images from text descriptions
    - Enhance prompts for better results
    - Prepare images for video generation
    - Support multiple output formats and styles
    """
    
    def __init__(self, fal_api_key: str):
        """
        Initialize the Image Editing Tool.
        
        Args:
            fal_api_key: FAL.ai API key for authentication
        """
        super().__init__(name="ImageEditingTool")
        self.fal_api_key = fal_api_key
        self.service = FALImageEditingService(fal_api_key)
        self.logger = logging.getLogger(__name__)
        
        self.logger.info("Image Editing Tool initialized")

    def execute(self, input_data: ImageEditingToolInput) -> ImageEditingToolOutput:
        """
        Execute the image editing or creation operation.
        
        Args:
            input_data: Input parameters for the operation
            
        Returns:
            ImageEditingToolOutput: Results of the operation
        """
        try:
            self.logger.info(f"Starting {input_data.operation} operation with prompt: {input_data.prompt[:100]}...")
            
            # Enhance the prompt based on the editing intent
            enhanced_prompt = self.service.enhance_prompt_for_editing(
                input_data.prompt, 
                input_data.editing_intent
            )
            
            self.logger.info(f"Enhanced prompt: {enhanced_prompt[:100]}...")
            
            # Execute the appropriate operation
            if input_data.operation.lower() == "edit":
                if not input_data.image_urls:
                    raise ValueError("Image URLs are required for editing operation")
                
                response = self._edit_images(input_data, enhanced_prompt)
                
            elif input_data.operation.lower() == "create":
                response = self._create_images(input_data, enhanced_prompt)
                
            else:
                raise ValueError(f"Unsupported operation: {input_data.operation}")
            
            # Prepare results for Veo3 if requested
            veo3_ready = []
            if input_data.prepare_for_veo3:
                for image in response.images:
                    veo3_data = self.service.prepare_for_veo3(
                        image["url"], 
                        enhancement_prompt=enhanced_prompt
                    )
                    veo3_ready.append(veo3_data)
            
            # Create output
            output = ImageEditingToolOutput(
                success=True,
                operation_type=input_data.operation,
                images=response.images,
                description=response.description,
                enhanced_prompt=enhanced_prompt,
                veo3_ready=veo3_ready,
                request_id=response.request_id,
                metadata={
                    "num_images": len(response.images),
                    "editing_intent": input_data.editing_intent,
                    "output_format": input_data.output_format,
                    "created_at": response.created_at.isoformat()
                }
            )
            
            self.logger.info(f"Image {input_data.operation} completed successfully: {response.request_id}")
            return output
            
        except Exception as e:
            error_msg = f"Image {input_data.operation} failed: {str(e)}"
            self.logger.error(error_msg)
            
            return ImageEditingToolOutput(
                success=False,
                operation_type=input_data.operation,
                description=error_msg,
                enhanced_prompt=enhanced_prompt if 'enhanced_prompt' in locals() else input_data.prompt,
                request_id=f"failed_{int(datetime.now().timestamp())}",
                metadata={"error": str(e)}
            )

    def _edit_images(self, input_data: ImageEditingToolInput, enhanced_prompt: str) -> ImageEditResponse:
        """
        Execute image editing operation.
        
        Args:
            input_data: Input parameters
            enhanced_prompt: Enhanced prompt for better results
            
        Returns:
            ImageEditResponse: Response from the editing service
        """
        edit_request = ImageEditRequest(
            prompt=enhanced_prompt,
            image_urls=input_data.image_urls,
            num_images=input_data.num_images,
            output_format=input_data.output_format,
            sync_mode=False  # Use URLs for better integration
        )
        
        return self.service.edit_image(edit_request)

    def _create_images(self, input_data: ImageEditingToolInput, enhanced_prompt: str) -> ImageEditResponse:
        """
        Execute image creation operation.
        
        Args:
            input_data: Input parameters
            enhanced_prompt: Enhanced prompt for better results
            
        Returns:
            ImageEditResponse: Response from the creation service
        """
        creation_request = ImageCreationRequest(
            prompt=enhanced_prompt,
            num_images=input_data.num_images,
            output_format=input_data.output_format,
            sync_mode=False  # Use URLs for better integration
        )
        
        return self.service.create_image(creation_request)

    def get_supported_operations(self) -> List[str]:
        """
        Get list of supported operations.
        
        Returns:
            list: List of supported operation types
        """
        return ["edit", "create"]

    def get_supported_intents(self) -> List[str]:
        """
        Get list of supported editing intents.
        
        Returns:
            list: List of supported editing intents
        """
        return ["enhance", "transform", "style", "product", "brand", "cinematic"]

    def validate_input(self, input_data: ImageEditingToolInput) -> Dict[str, Any]:
        """
        Validate input parameters for the tool.
        
        Args:
            input_data: Input parameters to validate
            
        Returns:
            dict: Validation result with success status and messages
        """
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check operation type
        if input_data.operation not in self.get_supported_operations():
            validation_result["valid"] = False
            validation_result["errors"].append(
                f"Unsupported operation: {input_data.operation}. "
                f"Supported: {', '.join(self.get_supported_operations())}"
            )
        
        # Check image URLs for edit operation
        if input_data.operation.lower() == "edit" and not input_data.image_urls:
            validation_result["valid"] = False
            validation_result["errors"].append("Image URLs are required for edit operation")
        
        # Check editing intent
        if input_data.editing_intent not in self.get_supported_intents():
            validation_result["warnings"].append(
                f"Unknown editing intent: {input_data.editing_intent}. "
                f"Supported: {', '.join(self.get_supported_intents())}"
            )
        
        # Check number of images
        if not (1 <= input_data.num_images <= 4):
            validation_result["valid"] = False
            validation_result["errors"].append("num_images must be between 1 and 4")
        
        # Check output format
        if input_data.output_format not in ["jpeg", "png"]:
            validation_result["valid"] = False
            validation_result["errors"].append("output_format must be 'jpeg' or 'png'")
        
        return validation_result
