"""
Data Gathering Tool for the Veo 3 Prompt-Generating Ad Agent.

This tool is responsible for collecting information from various sources:
- Web search using Brave Search API for product information, brand details, etc.
- File upload processing for reference images and documents
- Data extraction and processing for use in prompt generation

The tool outputs structured data that feeds into the MetadataGeneratorTool
and TimelineCreatorTool for comprehensive prompt creation.
"""

import os
import requests
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from tools.base_tool import BaseTool
from models import DataGatheringInput, DataGatheringOutput


class DataGatheringTool(BaseTool):
    """
    Tool for gathering data from web sources and user uploads.
    
    This tool integrates with external APIs and processes user-provided content
    to collect relevant information for video prompt generation. It focuses on
    extracting visual elements, brand information, and assembly/product details.
    """
    
    def __init__(self, brave_api_key: Optional[str] = None):
        """
        Initialize the DataGatheringTool.
        
        Args:
            brave_api_key: API key for Brave Search. If None, will try to get from environment.
        """
        super().__init__("DataGatheringTool")
        self.brave_api_key = brave_api_key or os.getenv("BRAVE_API_KEY")
        
        if not self.brave_api_key:
            self.logger.warning("No Brave API key provided. Web search functionality will be limited.")
    
    def execute(self, inputs: DataGatheringInput) -> DataGatheringOutput:
        """
        Execute data gathering from specified sources.
        
        Args:
            inputs: DataGatheringInput containing query and source specifications
            
        Returns:
            DataGatheringOutput: Collected data and extracted elements
        """
        try:
            # Validate inputs
            if isinstance(inputs, dict):
                inputs = DataGatheringInput(**inputs)
            
            self.log_execution_start(inputs)
            
            gathered_data = []
            key_elements = []
            assembled_elements = []
            
            # Process each data source
            for source in inputs.sources:
                if source.lower() == "web" and self.brave_api_key:
                    web_data = self._search_web(inputs.query, inputs.max_results)
                    gathered_data.extend(web_data)
                    
                    # Extract elements from web data
                    web_key_elements, web_assembled_elements = self._extract_elements_from_web_data(web_data)
                    key_elements.extend(web_key_elements)
                    assembled_elements.extend(web_assembled_elements)
                
                elif source.lower() == "upload":
                    # Placeholder for file upload processing
                    upload_data = self._process_uploads()
                    gathered_data.extend(upload_data)
            
            # Remove duplicates while preserving order
            key_elements = list(dict.fromkeys(key_elements))
            assembled_elements = list(dict.fromkeys(assembled_elements))
            
            output = DataGatheringOutput(
                gathered_data=gathered_data,
                key_elements=key_elements,
                assembled_elements=assembled_elements,
                success=True
            )
            
            self.log_execution_success(output)
            return output
            
        except Exception as e:
            error_response = self.handle_error(e, {"query": inputs.query if 'inputs' in locals() else "unknown"})
            return DataGatheringOutput(
                gathered_data=[],
                key_elements=[],
                assembled_elements=[],
                **error_response
            )
    
    def _search_web(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """
        Search the web using Brave Search API.
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            
        Returns:
            List of search results with title, description, and URL
        """
        try:
            headers = {
                "Accept": "application/json",
                "Accept-Encoding": "gzip",
                "X-Subscription-Token": self.brave_api_key
            }
            
            params = {
                "q": query,
                "count": min(max_results, 20),  # Brave API limit
                "search_lang": "en",
                "country": "US"
            }
            
            self.logger.info("Performing web search", query=query, max_results=max_results)
            
            response = requests.get(
                "https://api.search.brave.com/res/v1/web/search",
                headers=headers,
                params=params,
                timeout=10
            )
            
            response.raise_for_status()
            data = response.json()
            
            results = []
            for result in data.get("web", {}).get("results", []):
                results.append({
                    "title": result.get("title", ""),
                    "description": result.get("description", ""),
                    "url": result.get("url", ""),
                    "source": "web_search"
                })
            
            self.logger.info("Web search completed", results_count=len(results))
            return results
            
        except requests.RequestException as e:
            self.logger.error(f"Web search failed: {str(e)}")
            return []
        except Exception as e:
            self.logger.error(f"Unexpected error in web search: {str(e)}")
            return []
    
    def _extract_elements_from_web_data(self, web_data: List[Dict[str, Any]]) -> tuple[List[str], List[str]]:
        """
        Extract key visual elements and assembled elements from web search results.
        
        Args:
            web_data: List of web search results
            
        Returns:
            Tuple of (key_elements, assembled_elements)
        """
        key_elements = []
        assembled_elements = []
        
        # Generic keywords that indicate initial/key elements
        key_keywords = [
            "box", "package", "parts", "components", "pieces", "hardware",
            "instructions", "manual", "tools", "materials", "accessories",
            "unboxing", "opening", "contents"
        ]
        
        # Generic keywords that indicate assembled/final elements
        assembled_keywords = [
            "assembled", "completed", "finished", "built", "constructed",
            "product", "final", "result", "demonstration", "showcase",
            "functionality", "features", "usage", "operation"
        ]
        
        for item in web_data:
            text = f"{item.get('title', '')} {item.get('description', '')}".lower()
            
            # Extract key elements
            for keyword in key_keywords:
                if keyword in text and keyword not in [elem.lower() for elem in key_elements]:
                    key_elements.append(keyword.title())
            
            # Extract assembled elements
            for keyword in assembled_keywords:
                if keyword in text and keyword not in [elem.lower() for elem in assembled_elements]:
                    assembled_elements.append(keyword.title())
            
            # Extract brand-specific elements dynamically
            brand_elements = self._extract_brand_specific_elements(text)
            key_elements.extend(brand_elements["key"])
            assembled_elements.extend(brand_elements["assembled"])
        
        return key_elements, assembled_elements
    
    def _extract_brand_specific_elements(self, text: str) -> Dict[str, List[str]]:
        """
        Extract brand-specific visual elements from text dynamically.
        
        Args:
            text: Text to analyze for brand-specific elements
            
        Returns:
            Dictionary with 'key' and 'assembled' element lists
        """
        elements = {"key": [], "assembled": []}
        
        # Brand detection and element extraction
        brand_patterns = {
            "ikea": {
                "key": ["allen key", "cam lock", "wooden dowel", "assembly manual", "flat pack"],
                "assembled": ["scandinavian design", "furniture piece", "home furnishing"]
            },
            "tesla": {
                "key": ["charging cable", "key card", "mobile connector"],
                "assembled": ["electric vehicle", "autopilot", "touchscreen interface", "supercharger"]
            },
            "apple": {
                "key": ["lightning cable", "charging brick", "documentation", "stickers"],
                "assembled": ["ios device", "ecosystem integration", "premium design"]
            },
            "nike": {
                "key": ["shoebox", "tissue paper", "size tag"],
                "assembled": ["athletic footwear", "performance gear", "sport equipment"]
            },
            "samsung": {
                "key": ["usb cable", "adapter", "quick start guide"],
                "assembled": ["android device", "galaxy ecosystem", "display technology"]
            },
            "sony": {
                "key": ["cables", "remote control", "setup guide"],
                "assembled": ["entertainment system", "audio quality", "gaming console"]
            }
        }
        
        # Check for brand presence and extract elements
        for brand, brand_elements in brand_patterns.items():
            if brand in text:
                for keyword in brand_elements["key"]:
                    if keyword in text:
                        elements["key"].append(keyword.title())
                
                for keyword in brand_elements["assembled"]:
                    if keyword in text:
                        elements["assembled"].append(keyword.title())
        
        # Generic product category detection
        if any(word in text for word in ["furniture", "chair", "table", "desk"]):
            elements["key"].extend(["Assembly pieces", "Hardware kit", "Instructions"])
            elements["assembled"].extend(["Furniture piece", "Final setup"])
        
        if any(word in text for word in ["phone", "smartphone", "device", "electronics"]):
            elements["key"].extend(["Device box", "Accessories", "User manual"])
            elements["assembled"].extend(["Electronic device", "User interface"])
        
        if any(word in text for word in ["car", "vehicle", "automotive"]):
            elements["key"].extend(["Vehicle features", "Documentation"])
            elements["assembled"].extend(["Vehicle demonstration", "Driving experience"])
        
        return elements
    
    def _process_uploads(self) -> List[Dict[str, Any]]:
        """
        Process uploaded files for relevant information.
        
        This is a placeholder for file upload processing functionality.
        In a full implementation, this would:
        - Extract text from PDFs
        - Analyze images for visual elements
        - Process videos for scene information
        
        Returns:
            List of processed upload data
        """
        # Placeholder implementation
        self.logger.info("Processing uploads (placeholder)")
        return [
            {
                "source": "upload",
                "type": "placeholder",
                "content": "Upload processing not yet implemented",
                "elements": []
            }
        ]
