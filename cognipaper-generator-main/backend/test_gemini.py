#!/usr/bin/env python3
"""Test Gemini API connectivity."""

import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.services.gemini_provider import GeminiProvider

def test_gemini():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("❌ GEMINI_API_KEY not found in environment")
        return False

    try:
        provider = GeminiProvider(api_key=api_key)
        prompt = "Say 'Hello, Gemini is working!' in exactly those words."
        response = provider._generate(prompt)
        print(f"✅ Gemini Response: {response}")

        if "Hello, Gemini is working!" in response:
            print("✅ Gemini is working correctly!")
            return True
        else:
            print("⚠️  Gemini responded but not as expected")
            return False

    except Exception as e:
        print(f"❌ Gemini test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_gemini()
    sys.exit(0 if success else 1)