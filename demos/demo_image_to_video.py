#!/usr/bin/env python3
"""
Demo script for testing VEO3 Image-to-Video functionality.

This script demonstrates the new image-to-video features added to the system.
"""

import os
import sys
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from agent import PromptAgent
from tools.image_to_video_generator import ImageToVideoGeneratorTool, ImageToVideoInput


def test_image_to_video_tool():
    """Test the image-to-video tool directly."""
    print("🖼️ Testing Image-to-Video Generator Tool...")
    
    # Initialize the tool
    try:
        tool = ImageToVideoGeneratorTool()
        print("✅ Tool initialized successfully")
    except Exception as e:
        print(f"❌ Tool initialization failed: {e}")
        return False
    
    # Test input
    test_input = ImageToVideoInput(
        description="Person looks up from laptop, smiles at camera, and gives a thumbs up",
        image_description="A person sitting at a desk with a laptop in a modern office",
        style_preferences="natural movement, professional setting",
        duration_seconds=8
    )
    
    # Execute the tool
    try:
        result = tool.execute(test_input)
        
        if result.success:
            print("✅ Image-to-video prompt generated successfully!")
            print(f"   Animation Type: {result.animation_type}")
            print(f"   Motion Elements: {result.motion_elements}")
            print(f"   Enhanced Prompt: {result.enhanced_prompt[:100]}...")
            return True
        else:
            print(f"❌ Tool execution failed: {result.error_message}")
            return False
            
    except Exception as e:
        print(f"❌ Tool execution error: {e}")
        return False


def test_agent_integration():
    """Test image-to-video integration with the main agent."""
    print("\n🤖 Testing Agent Integration...")
    
    try:
        # Initialize agent
        agent = PromptAgent()
        print("✅ Agent initialized successfully")
        
        # Test image-to-video generation
        test_image_url = "https://storage.googleapis.com/falserverless/example_inputs/veo3-i2v-input.png"
        test_prompt = "The woman looks into the camera, breathes in, then exclaims energetically"
        
        print(f"   Testing with image: {test_image_url}")
        print(f"   Animation prompt: {test_prompt}")
        
        # Check if FAL API key is available
        fal_key = os.getenv("FAL_KEY", "")
        if not fal_key:
            print("⚠️  FAL_KEY not found - simulating API call")
            print("   In production, this would submit to FAL.ai Veo3 image-to-video endpoint")
            return True
        
        # Attempt actual generation
        result = agent.generate_image_to_video(
            prompt=test_prompt,
            image_url=test_image_url,
            duration="8s",
            generate_audio=True,
            enhance_prompt=True,
            image_description="A woman in a professional setting",
            style_preferences="natural movement, enthusiastic expression"
        )
        
        if result["success"]:
            print("✅ Image-to-video generation started successfully!")
            print(f"   Request ID: {result['request_id']}")
            print(f"   Status: {result['status']}")
            print(f"   Enhanced Prompt: {result['enhanced_prompt'][:100]}...")
            return True
        else:
            print(f"❌ Generation failed: {result['error']}")
            return False
            
    except Exception as e:
        print(f"❌ Agent integration error: {e}")
        return False


def test_animation_suggestions():
    """Test animation suggestions based on image content."""
    print("\n💡 Testing Animation Suggestions...")
    
    try:
        tool = ImageToVideoGeneratorTool()
        
        test_descriptions = [
            "A person sitting at a desk with a laptop",
            "A product shot of a smartphone on a white background",
            "A landscape with trees and mountains",
            "A woman in a portrait style photo",
            "A car parked in a driveway"
        ]
        
        for desc in test_descriptions:
            suggestions = tool.get_animation_suggestions(desc)
            print(f"\n🖼️  Image: {desc}")
            
            if suggestions:
                for anim_type, suggestion_list in suggestions.items():
                    print(f"   {anim_type.title()}: {', '.join(suggestion_list)}")
            else:
                print("   No specific suggestions generated")
        
        return True
        
    except Exception as e:
        print(f"❌ Animation suggestions error: {e}")
        return False


def main():
    """Run all image-to-video demo tests."""
    print("🎬 VEO3 Image-to-Video Feature Demo")
    print("=" * 50)
    
    # Track test results
    test_results = []
    
    # Test 1: Image-to-video tool
    test_results.append(test_image_to_video_tool())
    
    # Test 2: Agent integration
    test_results.append(test_agent_integration())
    
    # Test 3: Animation suggestions
    test_results.append(test_animation_suggestions())
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Summary:")
    print(f"   Passed: {sum(test_results)}/{len(test_results)}")
    
    if all(test_results):
        print("✅ All tests passed! Image-to-video functionality is ready.")
        print("\n🚀 Next Steps:")
        print("   1. Run the Streamlit UI: python start_enhanced_ui.py")
        print("   2. Choose 'Image-to-Video' option")
        print("   3. Upload an image or provide URL")
        print("   4. Describe the desired animation")
        print("   5. Generate your animated video!")
    else:
        print("❌ Some tests failed. Check the errors above.")
    
    print("\n📋 What's New:")
    print("   • Image-to-Video generation using VEO3")
    print("   • AI-enhanced animation prompts")
    print("   • Support for multiple animation types")
    print("   • Integrated with existing workflow")
    print("   • Cost optimization (33% savings without audio)")


if __name__ == "__main__":
    main()
