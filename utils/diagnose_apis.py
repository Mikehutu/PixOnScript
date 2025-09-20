#!/usr/bin/env python3
"""
Diagnostic script to test API connections and identify issues.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

import requests
from src.models import AppConfig
from src.llm_service import LLMService, LLMRequest


def test_brave_search_api():
    """Test Brave Search API with different approaches."""
    print("🔍 Testing Brave Search API...")
    
    api_key = os.getenv("BRAVE_API_KEY", "demo_key")
    if api_key == "demo_key":
        print("   ⚠️  Using demo key - 422 errors expected")
    
    # Test simple query
    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": api_key
    }
    
    # Simple test query
    params = {
        "q": "smartphone camera",
        "count": 3,
        "search_lang": "en",
        "country": "US"
    }
    
    try:
        response = requests.get(
            "https://api.search.brave.com/res/v1/web/search",
            headers=headers,
            params=params,
            timeout=10
        )
        
        if response.status_code == 200:
            print("   ✅ Brave Search API: Working!")
            data = response.json()
            results = data.get('web', {}).get('results', [])
            print(f"   📊 Found {len(results)} results")
        elif response.status_code == 422:
            print("   ❌ 422 Error - Likely API key issue or request format")
            print(f"   📋 Response: {response.text[:200]}...")
        elif response.status_code == 401:
            print("   ❌ 401 Error - Invalid API key")
        else:
            print(f"   ❌ HTTP {response.status_code}: {response.text[:100]}...")
            
    except Exception as e:
        print(f"   ❌ Request failed: {e}")


def test_openrouter_api():
    """Test OpenRouter API connection."""
    print("\n🤖 Testing OpenRouter API...")
    
    api_key = os.getenv("OPENROUTER_API_KEY", "demo_key")
    if api_key == "demo_key":
        print("   ⚠️  Using demo key - 401 errors expected")
    
    try:
        llm_service = LLMService(api_key)
        
        # Simple test request
        request = LLMRequest(
            prompt="Say 'Hello World'",
            max_tokens=10,
            temperature=0.1
        )
        
        response = llm_service.call_llm(request)
        print("   ✅ OpenRouter API: Working!")
        print(f"   📝 Response: {response.content[:50]}...")
        
    except Exception as e:
        if "401" in str(e):
            print("   ❌ 401 Error - Invalid API key (expected with demo key)")
        elif "429" in str(e):
            print("   ❌ 429 Error - Rate limit exceeded")
        else:
            print(f"   ❌ API Error: {e}")


def test_fal_api():
    """Test FAL API connection."""
    print("\n🎬 Testing FAL API...")
    
    api_key = os.getenv("FAL_KEY", "demo_key")
    if api_key == "demo_key":
        print("   ⚠️  Using demo key - authentication errors expected")
    
    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json"
    }
    
    try:
        # Test API status/health endpoint if available
        response = requests.get(
            "https://queue.fal.run/fal-ai/fast-sdxl",  # Example endpoint
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            print("   ✅ FAL API: Accessible!")
        elif response.status_code == 401:
            print("   ❌ 401 Error - Invalid API key (expected with demo key)")
        elif response.status_code == 404:
            print("   ⚠️  404 Error - Endpoint may not exist or need different path")
        else:
            print(f"   ❌ HTTP {response.status_code}: {response.text[:100]}...")
            
    except Exception as e:
        print(f"   ❌ Request failed: {e}")


def test_local_components():
    """Test local components without external APIs."""
    print("\n⚙️  Testing Local Components...")
    
    try:
        from src.agent import PromptAgent
        from src.models import AppConfig
        
        # Test with demo config
        config = AppConfig(
            brave_api_key="demo_key",
            fal_api_key="demo_key", 
            openrouter_api_key="demo_key",
            streamlit_auth_user="admin",
            streamlit_auth_pass="password",
            log_level="ERROR",  # Reduce noise
            max_video_duration=8
        )
        
        agent = PromptAgent(config)
        print("   ✅ Agent initialization: Working!")
        
        # Test session creation
        session_id = agent.start_new_session("test_session")
        print(f"   ✅ Session creation: {session_id}")
        
        # Test with minimal generation (will use fallback logic)
        result = agent.generate_prompt(
            description="Test product demo", 
            style_preferences="modern",
            duration_seconds=5,
            data_sources=[]  # Skip web search
        )
        
        if result['success']:
            print("   ✅ Prompt generation: Working!")
            print(f"   📊 Generated {len(result['yaml_prompt'])} character YAML")
        else:
            print(f"   ❌ Prompt generation failed: {result['error']}")
            
    except Exception as e:
        print(f"   ❌ Local component error: {e}")


def main():
    """Run all diagnostic tests."""
    print("🔧 Veo 3 Agent - API Diagnostics")
    print("=" * 50)
    
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    # Run tests
    test_brave_search_api()
    test_openrouter_api() 
    test_fal_api()
    test_local_components()
    
    print("\n" + "=" * 50)
    print("📋 Summary:")
    print("• 422 Brave Search errors = Expected with demo keys")
    print("• 401 OpenRouter errors = Expected with demo keys") 
    print("• 401 FAL API errors = Expected with demo keys")
    print("• Local components should work regardless of API keys")
    print("\n🎯 To fix API errors: Add real API keys to .env file")
    print("💡 The system works with fallback logic even without APIs!")


if __name__ == "__main__":
    main()
