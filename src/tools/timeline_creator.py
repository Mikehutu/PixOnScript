"""
Timeline Creator Tool for the Veo 3 Prompt-Generating Ad Agent.

This tool generates structured timelines for video sequences based on user descriptions
and metadata. It creates temporal sequences with appropriate timing, actions, and audio
descriptions that work together to form complete video narratives using LLM enhancement.
"""

import math
from typing import List, Dict, Any, Tuple, Optional
from pydantic import BaseModel

from tools.base_tool import BaseTool
from models import TimelineCreatorInput, TimelineCreatorOutput, TimelineStep, MetadataModel
from llm_service import LLMService


class TimelineCreatorTool(BaseTool):
    """
    Tool for creating structured video timelines from descriptions and metadata.
    
    This tool analyzes the content requirements and generates a sequence of timed
    events that tell a complete story. It considers pacing, visual flow, and audio
    synchronization to create engaging video sequences.
    """
    
    def __init__(self, llm_service: Optional[LLMService] = None):
        """
        Initialize the TimelineCreatorTool.
        
        Args:
            llm_service: Optional LLM service for enhanced timeline generation
        """
        super().__init__("TimelineCreatorTool")
        self.llm_service = llm_service
        
        # Timeline templates for different action types
        self.timeline_templates = {
            "assembly": [
                {"action_type": "opening", "duration_ratio": 0.15, "audio_type": "ambient"},
                {"action_type": "preparation", "duration_ratio": 0.20, "audio_type": "organization"},
                {"action_type": "main_assembly", "duration_ratio": 0.45, "audio_type": "construction"},
                {"action_type": "final_details", "duration_ratio": 0.15, "audio_type": "precision"},
                {"action_type": "reveal", "duration_ratio": 0.05, "audio_type": "completion"}
            ],
            "unboxing": [
                {"action_type": "approach", "duration_ratio": 0.10, "audio_type": "anticipation"},
                {"action_type": "opening", "duration_ratio": 0.25, "audio_type": "unwrapping"},
                {"action_type": "reveal", "duration_ratio": 0.30, "audio_type": "discovery"},
                {"action_type": "examination", "duration_ratio": 0.25, "audio_type": "exploration"},
                {"action_type": "presentation", "duration_ratio": 0.10, "audio_type": "showcase"}
            ],
            "demonstration": [
                {"action_type": "introduction", "duration_ratio": 0.15, "audio_type": "setup"},
                {"action_type": "feature_1", "duration_ratio": 0.25, "audio_type": "demonstration"},
                {"action_type": "feature_2", "duration_ratio": 0.25, "audio_type": "demonstration"},
                {"action_type": "integration", "duration_ratio": 0.25, "audio_type": "usage"},
                {"action_type": "conclusion", "duration_ratio": 0.10, "audio_type": "completion"}
            ]
        }
        
        # Audio descriptions for different types
        self.audio_descriptions = {
            "ambient": "Subtle ambient room sound",
            "unwrapping": "Paper rustling, package opening sounds",
            "organization": "Gentle placing sounds, organized arrangement",
            "construction": "Assembly sounds, tool usage, rhythmic building",
            "precision": "Focused work sounds, precise assembly",
            "completion": "Satisfying completion sound, ambient atmosphere",
            "anticipation": "Quiet ambient build-up",
            "discovery": "Reveal sounds, positive ambient",
            "exploration": "Gentle handling sounds, detailed examination",
            "showcase": "Clean presentation audio",
            "setup": "Professional ambient introduction",
            "demonstration": "Clear demonstration sounds",
            "usage": "Natural product usage audio"
        }
    
    def execute(self, inputs: TimelineCreatorInput) -> TimelineCreatorOutput:
        """
        Generate a structured timeline from description and metadata.
        
        Args:
            inputs: TimelineCreatorInput containing description, metadata, and duration
            
        Returns:
            TimelineCreatorOutput: Generated timeline steps and success status
        """
        try:
            # Validate inputs
            if isinstance(inputs, dict):
                inputs = TimelineCreatorInput(**inputs)
            
            self.log_execution_start(inputs)
            
            # Use LLM if available, otherwise fall back to template-based generation
            if self.llm_service:
                timeline_steps = self._generate_timeline_with_llm(inputs)
            else:
                # Analyze the description to determine timeline type
                timeline_type = self._determine_timeline_type(inputs.description, inputs.metadata)
                
                # Generate timeline steps using templates
                timeline_steps = self._generate_timeline_steps(
                    timeline_type=timeline_type,
                    duration_seconds=inputs.duration_seconds,
                    description=inputs.description,
                    metadata=inputs.metadata
                )
            
            output = TimelineCreatorOutput(
                timeline=timeline_steps,
                success=True
            )
            
            self.log_execution_success(output)
            return output
            
        except Exception as e:
            error_response = self.handle_error(e, {"description": inputs.description if 'inputs' in locals() else "unknown"})
            return TimelineCreatorOutput(
                timeline=[],
                **error_response
            )
    
    def _determine_timeline_type(self, description: str, metadata: MetadataModel) -> str:
        """
        Determine the appropriate timeline template based on description and metadata.
        
        Args:
            description: User's description
            metadata: Generated metadata
            
        Returns:
            String indicating timeline type
        """
        description_lower = description.lower()
        
        # Check for specific action keywords
        if any(word in description_lower for word in ["assemble", "build", "construct", "put together"]):
            return "assembly"
        elif any(word in description_lower for word in ["unbox", "open", "reveal", "unwrap"]):
            return "unboxing"
        else:
            return "demonstration"  # Default
    
    def _generate_timeline_steps(self, timeline_type: str, duration_seconds: int, 
                               description: str, metadata: MetadataModel) -> List[TimelineStep]:
        """
        Generate the complete timeline steps.
        
        Args:
            timeline_type: Type of timeline template to use
            duration_seconds: Total video duration
            description: Original description
            metadata: Generated metadata
            
        Returns:
            List of TimelineStep objects
        """
        template = self.timeline_templates.get(timeline_type, self.timeline_templates["demonstration"])
        
        timeline_steps = []
        current_time = 0
        
        for i, step_template in enumerate(template):
            # Calculate step duration
            step_duration = int(duration_seconds * step_template["duration_ratio"])
            if step_duration < 1:  # Minimum 1 second per step
                step_duration = 1
            
            # Calculate end time
            end_time = current_time + step_duration
            if i == len(template) - 1:  # Last step takes remaining time
                end_time = duration_seconds
            
            # Generate timestamp string
            timestamp = self._format_timestamp(current_time, end_time)
            
            # Generate action description
            action_description = self._generate_action_description(
                step_template["action_type"], 
                metadata, 
                description,
                timeline_type
            )
            
            # Generate audio description
            audio_description = self.audio_descriptions.get(
                step_template["audio_type"], 
                "Ambient sound"
            )
            
            # Create timeline step
            step = TimelineStep(
                sequence=i + 1,
                timestamp=timestamp,
                action=action_description,
                audio=audio_description
            )
            
            timeline_steps.append(step)
            current_time = end_time
        
        return timeline_steps
    
    def _format_timestamp(self, start_seconds: int, end_seconds: int) -> str:
        """
        Format timestamp in MM:SS-MM:SS format.
        
        Args:
            start_seconds: Start time in seconds
            end_seconds: End time in seconds
            
        Returns:
            Formatted timestamp string
        """
        def seconds_to_mmss(seconds):
            minutes = seconds // 60
            secs = seconds % 60
            return f"{minutes:02d}:{secs:02d}"
        
        return f"{seconds_to_mmss(start_seconds)}-{seconds_to_mmss(end_seconds)}"
    
    def _generate_action_description(self, action_type: str, metadata: MetadataModel, 
                                   description: str, timeline_type: str) -> str:
        """
        Generate specific action description for each timeline step.
        
        Args:
            action_type: Type of action (opening, preparation, etc.)
            metadata: Generated metadata
            description: Original description
            timeline_type: Overall timeline type
            
        Returns:
            Detailed action description
        """
        # Extract key elements from metadata
        key_elements = metadata.key_elements
        assembled_elements = metadata.assembled_elements
        
        # Action templates for different types
        action_templates = {
            "assembly": {
                "opening": f"Close-up of {key_elements[0] if key_elements else 'product box'} being opened, revealing neatly organized components",
                "preparation": f"Hands carefully laying out {', '.join(key_elements[:3]) if key_elements else 'parts and tools'} on clean work surface",
                "main_assembly": f"Time-lapse assembly sequence showing key connection points and {', '.join(key_elements[-2:]) if len(key_elements) > 1 else 'construction details'}",
                "final_details": f"Close-up detail shots of final assembly steps and {assembled_elements[0] if assembled_elements else 'quality checks'}",
                "reveal": f"Smooth reveal of completed {assembled_elements[0] if assembled_elements else 'product'} in context"
            },
            "unboxing": {
                "approach": f"Establishing shot of {key_elements[0] if key_elements else 'product package'} in clean environment",
                "opening": f"Careful opening of {key_elements[0] if key_elements else 'packaging'} with focus on reveal moment",
                "reveal": f"First look at {assembled_elements[0] if assembled_elements else 'product'} with dramatic lighting",
                "examination": f"Detailed exploration of {', '.join(assembled_elements[:2]) if assembled_elements else 'product features'} and components",
                "presentation": f"Final presentation of {assembled_elements[0] if assembled_elements else 'complete product'} in optimal lighting"
            },
            "demonstration": {
                "introduction": f"Opening shot establishing {assembled_elements[0] if assembled_elements else 'product'} and environment",
                "feature_1": f"Demonstration of primary {key_elements[0] if key_elements else 'feature'} with clear visual focus",
                "feature_2": f"Showcase of {key_elements[1] if len(key_elements) > 1 else 'secondary features'} and functionality",
                "integration": f"Real-world usage showing {assembled_elements[0] if assembled_elements else 'product'} in natural context",
                "conclusion": f"Final showcase of {assembled_elements[0] if assembled_elements else 'complete solution'} with professional framing"
            }
        }
        
        template_set = action_templates.get(timeline_type, action_templates["demonstration"])
        return template_set.get(action_type, f"Professional demonstration of {action_type} with clear visual focus")
    
    def _adjust_timeline_for_duration(self, timeline_steps: List[TimelineStep], 
                                    target_duration: int) -> List[TimelineStep]:
        """
        Adjust timeline steps to fit exact target duration.
        
        Args:
            timeline_steps: Initial timeline steps
            target_duration: Target duration in seconds
            
        Returns:
            Adjusted timeline steps
        """
        if not timeline_steps:
            return timeline_steps
        
        # Calculate current total duration
        last_step = timeline_steps[-1]
        current_end = int(last_step.timestamp.split('-')[1].split(':')[0]) * 60 + int(last_step.timestamp.split('-')[1].split(':')[1])
        
        if current_end == target_duration:
            return timeline_steps
        
        # Adjust proportionally
        ratio = target_duration / current_end
        adjusted_steps = []
        
        for step in timeline_steps:
            start_str, end_str = step.timestamp.split('-')
            
            # Parse current times
            start_min, start_sec = map(int, start_str.split(':'))
            end_min, end_sec = map(int, end_str.split(':'))
            
            start_total = start_min * 60 + start_sec
            end_total = end_min * 60 + end_sec
            
            # Adjust times
            new_start = int(start_total * ratio)
            new_end = int(end_total * ratio)
            
            # Ensure last step ends at target duration
            if step == timeline_steps[-1]:
                new_end = target_duration
            
            # Create adjusted step
            new_timestamp = self._format_timestamp(new_start, new_end)
            adjusted_step = TimelineStep(
                sequence=step.sequence,
                timestamp=new_timestamp,
                action=step.action,
                audio=step.audio
            )
            
            adjusted_steps.append(adjusted_step)
        
        return adjusted_steps
    
    def _generate_timeline_with_llm(self, inputs: TimelineCreatorInput) -> List[TimelineStep]:
        """
        Generate timeline using LLM service for enhanced quality.
        
        Args:
            inputs: TimelineCreatorInput containing description and metadata
            
        Returns:
            List of TimelineStep objects generated by LLM
        """
        try:
            # Prepare metadata for LLM
            metadata_dict = {
                "key_elements": inputs.metadata.key_elements if inputs.metadata else [],
                "camera_setup": inputs.metadata.camera_setup if inputs.metadata else "Dynamic camera work",
                "room_description": inputs.metadata.room_description if inputs.metadata else "Professional setting"
            }
            
            # Generate timeline using LLM
            timeline_data = self.llm_service.generate_timeline_sequence(
                inputs.description,
                metadata_dict,
                inputs.duration_seconds
            )
            
            # Convert to TimelineStep objects
            timeline_steps = []
            for step_data in timeline_data:
                step = TimelineStep(
                    sequence=step_data.get("sequence", len(timeline_steps) + 1),
                    timestamp=step_data.get("timestamp", "00:00-00:01"),
                    action=step_data.get("action", "Video action"),
                    audio=step_data.get("audio", "Audio description")
                )
                timeline_steps.append(step)
            
            self.logger.info(f"LLM-generated timeline with {len(timeline_steps)} steps")
            return timeline_steps
            
        except Exception as e:
            self.logger.error(f"LLM timeline generation failed: {e}")
            # Fall back to template-based generation
            timeline_type = self._determine_timeline_type(inputs.description, inputs.metadata)
            return self._generate_timeline_steps(
                timeline_type=timeline_type,
                duration_seconds=inputs.duration_seconds,
                description=inputs.description,
                metadata=inputs.metadata
            )
