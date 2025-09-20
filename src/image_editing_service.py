"""
FAL.ai Nano Banana Image Editing Service

This module provides integration with the FAL.ai Nano Banana API for image editing and creation.
It handles prompt submission, image editing, and result retrieval with proper error handling
and validation according to the official API specification.

The service supports:
- Image editing with natural language prompts
- Multiple image inputs
- Format control (JPEG/PNG)
- Integration with Veo3 workflow for image-to-video generation
"""

import fal_client
import logging
import time
import requests
import base64
import mimetypes
import os
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from pydantic import BaseModel, Field, validator
from pathlib import Path
import io


class ImageEditRequest(BaseModel):
    """Request model for image editing operations."""
    prompt: str = Field(..., description="The prompt for image editing")
    image_urls: List[str] = Field(..., description="List of URLs of input images for editing")
    num_images: int = Field(default=1, description="Number of images to generate", ge=1, le=4)
    output_format: str = Field(default="jpeg", description="Output format for the images")
    sync_mode: bool = Field(default=False, description="When true, images will be returned as data URIs")
    
    @validator('output_format')
    def validate_output_format(cls, v):
        if v not in ["jpeg", "png"]:
            raise ValueError("output_format must be 'jpeg' or 'png'")
        return v


class ImageEditResponse(BaseModel):
    """Response model for image editing operations."""
    images: List[Dict[str, Any]] = Field(..., description="The edited images")
    description: str = Field(..., description="Text description or response from Gemini")
    request_id: str = Field(..., description="Unique request identifier")
    created_at: datetime = Field(default_factory=datetime.now)


class ImageCreationRequest(BaseModel):
    """Request model for image creation from text prompts."""
    prompt: str = Field(..., description="The prompt for image creation")
    num_images: int = Field(default=1, description="Number of images to generate", ge=1, le=4)
    output_format: str = Field(default="jpeg", description="Output format for the images")
    sync_mode: bool = Field(default=False, description="When true, images will be returned as data URIs")
    
    @validator('output_format')
    def validate_output_format(cls, v):
        if v not in ["jpeg", "png"]:
            raise ValueError("output_format must be 'jpeg' or 'png'")
        return v


class FALImageEditingService:
    """
    Service class for interacting with FAL.ai Nano Banana API for image editing and creation.
    
    This service handles:
    1. Image editing with natural language prompts
    2. Image creation from text descriptions
    3. Format conversion and optimization
    4. Integration with Veo3 video generation workflow
    """
    
    # API endpoints
    IMAGE_EDIT_ENDPOINT = "fal-ai/nano-banana/edit"
    IMAGE_GENERATION_ENDPOINT = "fal-ai/flux/schnell"  # Using Flux for text-to-image generation
    
    def __init__(self, api_key: str):
        """
        Initialize the FAL Image Editing service.
        
        Args:
            api_key: FAL.ai API key for authentication
        """
        if not api_key:
            raise ValueError("FAL.ai API key is required")
            
        self.api_key = api_key
        self.logger = logging.getLogger(__name__)
        
        # Configure fal_client
        fal_client.api_key = api_key
        
        self.logger.info("FAL Image Editing Service initialized")

    def _process_image_urls(self, image_urls: List[str]) -> List[str]:
        """
        Process image URLs, uploading local files to FAL.ai storage.
        
        Args:
            image_urls: List of image URLs or local file paths
            
        Returns:
            List[str]: Processed URLs ready for FAL.ai API
        """
        processed_urls = []
        
        for url in image_urls:
            if url.startswith('file://') or (url.startswith('/') and os.path.exists(url)):
                # Local file - upload to FAL.ai storage
                try:
                    # Remove file:// prefix if present
                    local_path = url[7:] if url.startswith('file://') else url
                    uploaded_url = self.upload_image_to_fal(local_path)
                    processed_urls.append(uploaded_url)
                    self.logger.info(f"Uploaded local image to FAL.ai: {local_path} -> {uploaded_url}")
                except Exception as e:
                    self.logger.error(f"Failed to upload local image {url}: {e}")
                    raise
            elif url.startswith('http://') or url.startswith('https://'):
                # Valid HTTP/HTTPS URL - use as is
                processed_urls.append(url)
            elif url.startswith('data:'):
                # Data URI - use as is (FAL.ai supports these)
                processed_urls.append(url)
            else:
                self.logger.warning(f"Unexpected URL format: {url}")
                # Try to treat as local file path
                if os.path.exists(url):
                    try:
                        uploaded_url = self.upload_image_to_fal(url)
                        processed_urls.append(uploaded_url)
                        self.logger.info(f"Uploaded local image to FAL.ai: {url} -> {uploaded_url}")
                    except Exception as e:
                        self.logger.error(f"Failed to upload image {url}: {e}")
                        raise
                else:
                    raise ValueError(f"Invalid image URL or file path: {url}")
        
        return processed_urls

    def _log_queue_update(self, update):
        """Log queue updates during processing."""
        if hasattr(update, 'logs') and update.logs:
            for log in update.logs:
                if isinstance(log, dict) and 'message' in log:
                    self.logger.info(f"FAL Queue: {log['message']}")
                else:
                    self.logger.info(f"FAL Queue: {str(log)}")

    def upload_image_to_fal(self, image_path: str) -> str:
        """
        Upload a local image file to FAL.ai and get the URL.
        
        Args:
            image_path: Local path to the image file
            
        Returns:
            str: URL of the uploaded image
        """
        try:
            # Check if file exists
            if not os.path.exists(image_path):
                raise FileNotFoundError(f"Image file not found: {image_path}")
            
            # Get MIME type for the file
            mime_type, _ = mimetypes.guess_type(image_path)
            if not mime_type or not mime_type.startswith('image/'):
                # Default to common image types based on extension
                ext = Path(image_path).suffix.lower()
                mime_type_map = {
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg', 
                    '.png': 'image/png',
                    '.gif': 'image/gif',
                    '.bmp': 'image/bmp',
                    '.webp': 'image/webp'
                }
                mime_type = mime_type_map.get(ext, 'image/jpeg')
            
            self.logger.info(f"Uploading image to FAL.ai: {image_path} ({mime_type})")
            
            # Read image data
            with open(image_path, 'rb') as f:
                image_data = f.read()
            
            # Upload to FAL.ai storage
            upload_result = fal_client.upload(image_data, mime_type)
            
            # Handle different response formats
            if isinstance(upload_result, str):
                uploaded_url = upload_result
            elif hasattr(upload_result, 'url'):
                uploaded_url = upload_result.url
            elif isinstance(upload_result, dict) and 'url' in upload_result:
                uploaded_url = upload_result['url']
            else:
                raise ValueError(f"Unexpected upload result format: {upload_result}")
            
            self.logger.info(f"Successfully uploaded image: {image_path} -> {uploaded_url}")
            return uploaded_url
                
        except Exception as e:
            error_msg = f"Failed to upload image to FAL.ai: {image_path} - {str(e)}"
            self.logger.error(error_msg)
            raise Exception(error_msg)

    def edit_image(self, request: ImageEditRequest) -> ImageEditResponse:
        """
        Edit images using the Nano Banana API.
        
        Args:
            request: Image editing request parameters
            
        Returns:
            ImageEditResponse: Response containing edited images and metadata
        """
        try:
            self.logger.info(f"Starting image editing with prompt: {request.prompt[:100]}...")
            
            # Process image URLs - convert local files to data URIs
            processed_image_urls = self._process_image_urls(request.image_urls)
            self.logger.info(f"Processed {len(processed_image_urls)} image URLs for FAL.ai API")
            
            # Prepare request data
            request_data = {
                "prompt": request.prompt,
                "image_urls": processed_image_urls,
                "num_images": request.num_images,
                "output_format": request.output_format,
                "sync_mode": request.sync_mode
            }
            
            self.logger.info(f"Submitting image edit request with {len(processed_image_urls)} images")
            
            # Submit to FAL.ai Nano Banana API
            result = fal_client.subscribe(
                self.IMAGE_EDIT_ENDPOINT,
                arguments=request_data,
                with_logs=True,
                on_queue_update=self._log_queue_update
            )
            
            # Parse response
            if result and "images" in result:
                response = ImageEditResponse(
                    images=result["images"],
                    description=result.get("description", "Image editing completed"),
                    request_id=result.get("request_id", f"fal_edit_{int(time.time())}"),
                    created_at=datetime.now()
                )
                
                self.logger.info(f"Image editing completed successfully: {response.request_id}")
                return response
            else:
                raise Exception(f"Unexpected API response format: {result}")
                
        except Exception as e:
            error_msg = f"FAL.ai image editing failed: {str(e)}"
            self.logger.error(error_msg)
            raise Exception(error_msg)

    def create_image(self, request: ImageCreationRequest) -> ImageEditResponse:
        """
        Create images from text prompts using Flux API.
        
        Args:
            request: Image creation request parameters
            
        Returns:
            ImageEditResponse: Response containing created images and metadata
        """
        try:
            self.logger.info(f"Starting image creation with prompt: {request.prompt[:100]}...")
            
            # Prepare request data for Flux API
            request_data = {
                "prompt": request.prompt,
                "num_images": request.num_images,
                "image_size": "landscape_4_3",  # Default for ad content
                "num_inference_steps": 4,  # Fast generation
                "guidance_scale": 3.5,
                "enable_safety_checker": True,
                "output_format": request.output_format,
                "sync_mode": request.sync_mode
            }
            
            self.logger.info(f"Submitting image creation request")
            
            # Submit to FAL.ai Flux API
            result = fal_client.subscribe(
                self.IMAGE_GENERATION_ENDPOINT,
                arguments=request_data,
                with_logs=True,
                on_queue_update=self._log_queue_update
            )
            
            # Parse response and format as ImageEditResponse for consistency
            if result and "images" in result:
                # Convert Flux response format to match Nano Banana format
                images = []
                for img in result["images"]:
                    if isinstance(img, dict) and "url" in img:
                        images.append({"url": img["url"]})
                    elif isinstance(img, str):
                        images.append({"url": img})
                
                response = ImageEditResponse(
                    images=images,
                    description=f"Created image from prompt: {request.prompt[:100]}",
                    request_id=result.get("request_id", f"fal_create_{int(time.time())}"),
                    created_at=datetime.now()
                )
                
                self.logger.info(f"Image creation completed successfully: {response.request_id}")
                return response
            else:
                raise Exception(f"Unexpected API response format: {result}")
                
        except Exception as e:
            error_msg = f"FAL.ai image creation failed: {str(e)}"
            self.logger.error(error_msg)
            raise Exception(error_msg)

    def download_image(self, image_url: str, save_path: str) -> str:
        """
        Download an image from URL and save it locally.
        
        Args:
            image_url: URL of the image to download
            save_path: Local path where to save the image
            
        Returns:
            str: Path to the saved image file
        """
        try:
            response = requests.get(image_url, timeout=30)
            response.raise_for_status()
            
            # Ensure directory exists
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)
            
            with open(save_path, 'wb') as f:
                f.write(response.content)
            
            self.logger.info(f"Image downloaded and saved to: {save_path}")
            return save_path
            
        except Exception as e:
            self.logger.error(f"Failed to download image from {image_url}: {e}")
            raise

    def prepare_for_veo3(self, image_url: str, enhancement_prompt: str = "") -> Dict[str, Any]:
        """
        Prepare an edited/created image for use in Veo3 video generation.
        
        Args:
            image_url: URL of the edited/created image
            enhancement_prompt: Optional prompt for further enhancement
            
        Returns:
            dict: Prepared data for Veo3 image-to-video workflow
        """
        return {
            "image_url": image_url,
            "enhancement_prompt": enhancement_prompt,
            "source": "fal_image_editing",
            "created_at": datetime.now().isoformat(),
            "ready_for_veo3": True
        }

    def enhance_prompt_for_editing(self, base_prompt: str, editing_intent: str) -> str:
        """
        Enhance a basic prompt for better image editing results.
        
        Args:
            base_prompt: Basic description of desired changes
            editing_intent: Intent of the editing (enhance, transform, style, etc.)
            
        Returns:
            str: Enhanced prompt optimized for Nano Banana API
        """
        enhancement_templates = {
            "enhance": "Enhance and improve the image quality: {prompt}. Make it more vibrant, sharp, and professional looking.",
            "transform": "Transform the image: {prompt}. Create a dramatic visual transformation while maintaining key elements.",
            "style": "Apply artistic style to the image: {prompt}. Create a stylized version with enhanced visual appeal.",
            "product": "Edit the product image: {prompt}. Make it suitable for advertising with clean, attractive presentation.",
            "brand": "Apply brand styling: {prompt}. Create a professional, brand-appropriate version.",
            "cinematic": "Make the image cinematic: {prompt}. Add dramatic lighting, composition, and visual effects."
        }
        
        template = enhancement_templates.get(editing_intent.lower(), "{prompt}")
        return template.format(prompt=base_prompt)
