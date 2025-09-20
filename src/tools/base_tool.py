"""
Base tool class for the Veo 3 Prompt-Generating Ad Agent.

This module provides the abstract base class that all tools inherit from,
ensuring consistent interface and error handling across the tool suite.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Type
from pydantic import BaseModel
import logging
import structlog


class BaseTool(ABC):
    """
    Abstract base class for all tools in the Veo 3 system.
    
    This class defines the common interface that all tools must implement:
    - execute() method for tool execution
    - Structured logging capabilities
    - Error handling patterns
    - Input/output validation through Pydantic models
    
    All tools should inherit from this class to ensure consistency
    and proper integration with the PromptAgent orchestrator.
    """
    
    def __init__(self, name: str):
        """
        Initialize the base tool.
        
        Args:
            name: Human-readable name for the tool
        """
        self.name = name
        self.logger = structlog.get_logger().bind(tool=name)
    
    @abstractmethod
    def execute(self, inputs: BaseModel) -> BaseModel:
        """
        Execute the tool with given inputs.
        
        This method must be implemented by all subclasses to define
        the specific functionality of each tool.
        
        Args:
            inputs: Pydantic model containing tool inputs
            
        Returns:
            BaseModel: Pydantic model containing tool outputs
            
        Raises:
            Exception: Any tool-specific execution errors
        """
        pass
    
    def validate_inputs(self, inputs: Any, expected_type: Type[BaseModel]) -> BaseModel:
        """
        Validate and convert inputs to expected Pydantic model.
        
        Args:
            inputs: Raw input data
            expected_type: Expected Pydantic model type
            
        Returns:
            BaseModel: Validated input model
            
        Raises:
            ValueError: If inputs don't match expected schema
        """
        try:
            if isinstance(inputs, expected_type):
                return inputs
            elif isinstance(inputs, dict):
                return expected_type(**inputs)
            else:
                raise ValueError(f"Inputs must be {expected_type.__name__} or dict")
        except Exception as e:
            self.logger.error("Input validation failed", error=str(e), inputs=inputs)
            raise ValueError(f"Input validation failed: {e}")
    
    def handle_error(self, error: Exception, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Standard error handling for tools.
        
        Args:
            error: The exception that occurred
            context: Additional context for logging
            
        Returns:
            Dict: Error response with success=False and error message
        """
        context = context or {}
        self.logger.error(
            "Tool execution failed",
            error=str(error),
            error_type=type(error).__name__,
            **context
        )
        
        return {
            "success": False,
            "error_message": str(error),
            "error_type": type(error).__name__
        }
    
    def log_execution_start(self, inputs: BaseModel):
        """Log the start of tool execution."""
        self.logger.info("Tool execution started", inputs=inputs.dict())
    
    def log_execution_success(self, outputs: BaseModel):
        """Log successful tool execution."""
        self.logger.info("Tool execution completed successfully")
    
    def __str__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}')"
    
    def __repr__(self) -> str:
        return self.__str__()
