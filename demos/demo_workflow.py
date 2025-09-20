#!/usr/bin/env python3
"""
Demo script for the Veo 3 Prompt-Generating Ad Agent.

This script demonstrates the complete workflow from user description
to final YAML prompt generation, showing how the system works with
any product or brand within the 8-second Veo 3 constraint.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.agent import PromptAgent
from src.models import AppConfig


def demo_workflow():
    """Demonstrate the complete workflow with different product examples."""
    print("🎬 Veo 3 Prompt-Generating Ad Agent - Demo Workflow")
    print("=" * 60)
    print("✨ This system works with ANY product or brand!")
    print("⏱️  All videos optimized for 8-second Veo 3 limit")
    print()
    
    # Demo examples for different product categories
    demo_cases = [
        {
            "name": "Smartphone Camera Features",
            "description": "Create a video showcasing a new smartphone's triple camera system with night mode and portrait features in a modern tech environment",
            "style": "sleek, high-tech, premium lighting",
            "duration": 8
        },
        {
            "name": "Coffee Machine Brewing",
            "description": "Show an automatic espresso machine brewing the perfect cup with steam, grinding, and final presentation in a cozy kitchen",
            "style": "warm, inviting, artisanal",
            "duration": 6
        },
        {
            "name": "Electric Scooter Demo",
            "description": "Demonstrate a foldable electric scooter's portability and speed in an urban environment",
            "style": "dynamic, urban, energetic",
            "duration": 8
        }
    ]
    
    # Initialize agent (without API keys for demo)
    try:
        config = AppConfig(
            brave_api_key="demo_key",
            fal_api_key="demo_key",
            openrouter_api_key="demo_key",
            streamlit_auth_user="admin",
            streamlit_auth_pass="password",
            log_level="INFO",
            max_video_duration=8
        )
        
        agent = PromptAgent(config)
        print("✅ Agent initialized successfully")
        print()
        
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}")
        return
    
    # Process each demo case
    for i, case in enumerate(demo_cases, 1):
        print(f"📝 Demo {i}: {case['name']}")
        print("-" * 40)
        print(f"Description: {case['description']}")
        print(f"Style: {case['style']}")
        print(f"Duration: {case['duration']} seconds")
        print()
        
        try:
            # Start new session
            session_id = agent.start_new_session(f"demo_{i}")
            print(f"🆔 Session started: {session_id}")
            
            # Generate prompt (without web search for demo)
            result = agent.generate_prompt(
                description=case['description'],
                style_preferences=case['style'],
                duration_seconds=case['duration'],
                data_sources=[]  # No web search for demo
            )
            
            if result['success']:
                print("✅ Prompt generation successful!")
                
                # Show key results
                metadata = result['metadata']
                timeline = result['timeline']
                
                print(f"   📋 Prompt Name: {metadata['prompt_name']}")
                print(f"   🎨 Base Style: {metadata['base_style'][:60]}...")
                print(f"   🎬 Timeline Steps: {len(timeline)}")
                print(f"   ⏱️  Duration: {case['duration']} seconds")
                
                # Show timeline overview
                print("   📅 Timeline Overview:")
                for step in timeline:
                    print(f"      {step['sequence']}. {step['timestamp']} - {step['action'][:50]}...")
                
                # Show YAML length
                yaml_prompt = result['yaml_prompt']
                print(f"   📄 Generated YAML: {len(yaml_prompt)} characters")
                
                # Validate the YAML
                from src.models import YAMLPromptSchema
                try:
                    schema = YAMLPromptSchema.from_yaml(yaml_prompt)
                    if schema.validate_timeline_sequence():
                        print("   ✅ YAML validation: PASSED")
                    else:
                        print("   ⚠️  YAML validation: Timeline sequence issue")
                except Exception as e:
                    print(f"   ❌ YAML validation: FAILED ({e})")
                
                print("   💡 Ready for user review and editing!")
                
            else:
                print(f"❌ Generation failed: {result['error']}")
            
            print()
            
        except Exception as e:
            print(f"❌ Error processing demo case: {e}")
            print()
    
    # Show workflow summary
    print("=" * 60)
    print("🎯 Workflow Summary")
    print("=" * 60)
    print("1. 📝 User Input: Any product description + preferences")
    print("2. 🔍 Research: Optional web search for product context")
    print("3. 🤖 LLM Enhancement: AI improves descriptions and generates metadata")
    print("4. ⚙️  Generate: Automatic YAML prompt creation with timeline")
    print("5. 📋 Review: User reviews and edits generated YAML")
    print("6. ✅ Approve: Final approval and submission to Veo 3")
    print("7. 🎬 Generate: Video creation via FAL.ai API")
    print("8. 📥 Download: Completed 8-second video")
    print()
    print("💡 Key Benefits:")
    print("   • Works with ANY product or brand")
    print("   • LLM-powered prompt enhancement via OpenRouter")
    print("   • Optimized for 8-second Veo 3 constraint")
    print("   • User can edit YAML before generation")
    print("   • Real-time validation and error checking")
    print("   • Professional-quality prompt structure")
    print()
    print("🔑 Required API Keys:")
    print("   • OPENROUTER_API_KEY: For LLM prompt enhancement")
    print("   • BRAVE_API_KEY: For web research (optional)")
    print("   • FAL_KEY: For Veo 3 video generation")
    print()
    print("🚀 Ready to launch Streamlit UI with: streamlit run src/ui.py")


def show_example_yaml():
    """Show an example of generated YAML structure."""
    print("\n" + "=" * 60)
    print("📄 Example Generated YAML Structure")
    print("=" * 60)
    
    example_yaml = """
metadata:
  prompt_name: "Smartphone Camera Demonstration"
  base_style: "cinematic, photorealistic, 4K, sleek, high-tech, premium lighting"
  aspect_ratio: "16:9"
  room_description: "Modern tech environment with professional lighting"
  camera_setup: "Dynamic camera work showcasing product features with professional framing"
  key_elements:
    - "Smartphone"
    - "Triple camera system"
    - "Night mode"
    - "Portrait features"
  assembled_elements:
    - "Camera demonstration"
    - "Photo results"
    - "Feature showcase"
  negative_prompts:
    - "Blurry footage"
    - "Poor lighting"
    - "Cluttered background"

timeline:
  - sequence: 1
    timestamp: "00:00-00:02"
    action: "Close-up of smartphone with triple camera system visible"
    audio: "Professional ambient introduction"
  - sequence: 2
    timestamp: "00:02-00:04"
    action: "Demonstration of night mode capture with low light environment"
    audio: "Camera shutter and ambient tech sounds"
  - sequence: 3
    timestamp: "00:04-00:06"
    action: "Portrait mode feature showing depth effect in real-time"
    audio: "Smooth transition sounds"
  - sequence: 4
    timestamp: "00:06-00:07"
    action: "Quick montage of captured photos with stunning results"
    audio: "Upbeat demonstration music"
  - sequence: 5
    timestamp: "00:07-00:08"
    action: "Final showcase of smartphone in professional lighting"
    audio: "Completion sound with premium feel"
"""
    
    print("📋 This YAML structure is automatically generated and can be edited by users:")
    print(example_yaml)
    print("💡 Users can modify any part before sending to Veo 3!")


if __name__ == "__main__":
    demo_workflow()
    show_example_yaml()
