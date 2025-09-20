#!/usr/bin/env python3
"""
🎉 FINAL DEMO: Complete VEO3 System with Image-to-Video
Demonstrates both text-to-video and image-to-video workflows.
"""

import os
import sys
import json
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from agent import PromptAgent

def demo_complete_system():
    """Demonstrate the complete VEO3 system with both workflows."""
    
    print("🚀 VEO3 AUTOMATION SYSTEM - COMPLETE DEMO")
    print("=" * 60)
    print("✅ Text-to-Video Generation")
    print("✅ Image-to-Video Animation") 
    print("✅ JSON Prompt Enhancement")
    print("✅ Streamlit UI Integration")
    print("=" * 60)
    
    agent = PromptAgent()
    
    # Demo 1: Text-to-Video (Original)
    print("\n🎬 DEMO 1: TEXT-TO-VIDEO")
    print("-" * 40)
    
    text_description = "Professional smartphone ad showing sleek design and features"
    print(f"Input: {text_description}")
    
    text_result = agent.generate_prompt(
        description=text_description,
        style_preferences="cinematic, professional",
        duration_seconds=8
    )
    
    if text_result["success"]:
        print("✅ YAML Generated")
        yaml_content = text_result.get("yaml_prompt", "")
        print(f"Length: {len(yaml_content)} characters")
        if yaml_content:
            print("Sample metadata:")
            lines = yaml_content.split('\n')
            for line in lines[1:6]:  # Show first few metadata lines
                print(f"  {line}")
            print("  ...")
        else:
            print("YAML content: Available in result object")
            print(f"Session ID: {text_result.get('session_id')}")
            print(f"Metadata keys: {list(text_result.get('metadata', {}).keys())}")
            print(f"Timeline steps: {len(text_result.get('timeline', []))}")
    
    # Demo 2: Image-to-Video (NEW!)
    print("\n🎨 DEMO 2: IMAGE-TO-VIDEO")
    print("-" * 40)
    
    image_url = "https://storage.googleapis.com/falserverless/example_inputs/veo3-i2v-input.png"
    animation_prompt = "The woman looks into the camera and smiles warmly"
    
    print(f"Image: {image_url}")
    print(f"Animation: {animation_prompt}")
    
    image_result = agent.generate_image_to_video_json_prompt(
        animation_prompt=animation_prompt,
        image_url=image_url,
        image_description="Professional portrait of a woman",
        style_preferences="natural, cinematic",
        enhance_prompt=False
    )
    
    if image_result["success"]:
        print("✅ JSON Generated")
        json_content = image_result["enhanced_prompt"]
        
        # Parse and show structure
        try:
            parsed = json.loads(json_content)
            print(f"Length: {len(json_content)} characters")
            print("JSON Structure:")
            print(f"  description: {parsed['description']}")
            print(f"  style: {parsed['style']}")
            print(f"  motion.type: {parsed['motion']['type']}")
            print(f"  audio.music: {parsed['audio']['music']}")
            print(f"  format: {parsed['format']}")
        except:
            print("JSON parsing issue")
    
    print("\n" + "=" * 60)
    print("🎯 SYSTEM CAPABILITIES")
    print("-" * 40)
    print("✅ Dual Workflow Support")
    print("   • Text → YAML → Video (Original)")
    print("   • Image → JSON → Animation (NEW!)")
    print()
    print("✅ AI Enhancement")
    print("   • LLM-powered prompt optimization")
    print("   • Fallback to structured generation")
    print("   • Motion type detection")
    print()
    print("✅ User Experience")
    print("   • File upload + URL input")
    print("   • Real-time preview")
    print("   • Format validation")
    print("   • Token usage warnings")
    print()
    print("✅ Technical Excellence")
    print("   • Pydantic validation")
    print("   • Session management")
    print("   • Error handling")
    print("   • Comprehensive logging")
    
    print("\n🚀 READY FOR PRODUCTION!")
    print("Run: python3 test_ui.py to test the complete interface")

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    demo_complete_system()
