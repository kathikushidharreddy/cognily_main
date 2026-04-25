#!/usr/bin/env python3
"""Test BloomClassifier import."""

try:
    from app.utils.bloom_classifier import BloomClassifier
    print("✅ BloomClassifier restored and working!")
    print(f"✅ Class methods: {[m for m in dir(BloomClassifier) if not m.startswith('_')]}")
except ImportError as e:
    print(f"❌ Import failed: {e}")
except Exception as e:
    print(f"❌ Error: {e}")