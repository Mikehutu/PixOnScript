#!/usr/bin/env python3
"""
Quick test to show full enhanced prompts for image-to-video generation.
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from agent import PromptAgent

def show_enhanced_prompts():
    """Show complete enhanced prompts without token usage."""
    
    print("🎯 Image-to-Video Enhanced Prompt Demo")
    print("=" * 50)
    
    agent = PromptAgent()
    
    # Test case
    image_url = "https://storage.googleapis.com/falserverless/example_inputs/veo3-i2v-input.png"
    animation_prompt = "The woman looks into the camera, breathes in, then exclaims energetically"
    
    print(f"📸 Image: {image_url}")
    print(f"💭 Original: {animation_prompt}")
    print("\n" + "="*50)
    
    # Generate enhanced prompt
    result = agent.generate_image_to_video_json_prompt(
        animation_prompt=animation_prompt,
        image_url=image_url,
        image_description="Professional portrait of a woman in business attire",
        style_preferences="cinematic, professional lighting",
        enhance_prompt=True
    )
    
    if result["success"]:
        print("✅ ENHANCED PROMPT:")
        print("-" * 30)
        print(result["enhanced_prompt"])
        
        print(f"\n📊 ANALYSIS:")
        print(f"   Original Length: {len(animation_prompt)} characters")
        print(f"   Enhanced Length: {len(result['enhanced_prompt'])} characters") 
        print(f"   Enhancement Ratio: {len(result['enhanced_prompt'])/len(animation_prompt):.1f}x longer")
        print(f"   Animation Type: {result['animation_type']}")
        print(f"   Motion Elements: {result['motion_elements']}")
        
        if "json_prompt" in result:
            print(f"\n🏗️ JSON STRUCTURE:")
            json_prompt = result["json_prompt"]
            if hasattr(json_prompt, 'model_dump'):
                data = json_prompt.model_dump()
                print(f"   Description: {data['description'][:80]}...")
                print(f"   Style: {data['style']}")
                print(f"   Camera: {data['camera']}")
                print(f"   Motion Type: {data['motion']['type']}")
                print(f"   Elements: {len(data['elements'])} items")
                print(f"   Keywords: {', '.join(data['keywords'])}")
        
        print(f"\n🚀 READY FOR FAL.AI:")
        print("   This enhanced prompt provides much more detail for better video generation")
        print("   The JSON structure ensures all aspects of the animation are covered")
        print("   No tokens spent - this is just the prompt preparation phase!")
        
    else:
        print(f"❌ Failed: {result.get('error')}")

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    show_enhanced_prompts()
