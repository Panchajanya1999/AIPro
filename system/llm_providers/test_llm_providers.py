#!/usr/bin/env python3
"""
Test script for LLM providers
This script tests the multi-provider LLM system without running a full interview.
"""

import logging
import os
import sys

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add backend directory to path for imports
backend_dir = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
sys.path.insert(0, backend_dir)

from config import config  # noqa: E402
from system.llm_providers.llm_provider import LLMProvider, get_llm_client  # noqa: E402

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_llm_provider(provider_name: str):
    """Test a specific LLM provider"""
    print(f"\n{'=' * 50}")
    print(f"Testing {provider_name.upper()} Provider")
    print(f"{'=' * 50}")

    try:
        # Set provider in environment
        original_provider = os.environ.get("LLM_PROVIDER")
        os.environ["LLM_PROVIDER"] = provider_name

        # Get LLM client
        llm_client = get_llm_client(logger=logger)

        # Test simple chat completion
        test_message = "Say 'Hello from {provider}' and nothing else."
        response = llm_client.chat_completion(
            messages=[
                {"role": "user", "content": test_message.format(provider=provider_name)}
            ],
            max_tokens=50,
        )

        print(f"✅ SUCCESS: {provider_name}")
        print(f"   Response: {response.content}")
        print(f"   Model: {response.model}")
        print(f"   Provider: {response.provider}")
        if response.usage:
            print(f"   Tokens: {response.usage}")

        return True

    except ImportError as e:
        print(f"❌ DEPENDENCY MISSING: {provider_name}")
        print(f"   Error: {e}")
        print(f"   Install with: pip install {provider_name}")
        return False

    except Exception as e:
        print(f"❌ ERROR: {provider_name}")
        print(f"   Error: {e}")
        return False

    finally:
        # Restore original provider
        if original_provider:
            os.environ["LLM_PROVIDER"] = original_provider
        elif "LLM_PROVIDER" in os.environ:
            del os.environ["LLM_PROVIDER"]


def main():
    """Main test function"""
    print("AIPPro LLM Provider Test")
    print("========================")
    print("Current configuration:")
    print(f"  Provider: {config.llm_provider}")
    print(f"  Model: {config.llm_model}")
    print(f"  Temperature: {config.llm_temperature}")

    # Test each provider
    providers = ["openai", "groq", "anthropic", "ollama", "openrouter"]
    results = {}

    for provider in providers:
        results[provider] = test_llm_provider(provider)

    # Summary
    print(f"\n{'=' * 50}")
    print("Test Summary")
    print(f"{'=' * 50}")

    for provider, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{provider:12}: {status}")

    # Test current configured provider
    print(f"\n{'=' * 50}")
    print("Testing Current Configuration")
    print(f"{'=' * 50}")

    try:
        llm_client = get_llm_client(logger=logger)
        response = llm_client.chat_completion(
            messages=[{"role": "user", "content": "Test current configuration"}],
            max_tokens=50,
        )
        print(f"✅ Current provider ({config.llm_provider}) working")
        print(f"   Response: {response.content}")

    except Exception as e:
        print(f"❌ Current provider ({config.llm_provider}) failed")
        print(f"   Error: {e}")


if __name__ == "__main__":
    main()
