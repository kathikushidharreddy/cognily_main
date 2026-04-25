from __future__ import annotations

import os
from typing import Optional

from .gemini_provider import GeminiProvider
from .llm_provider import LLMProvider


def get_llm_provider() -> Optional[LLMProvider]:
    provider = (os.getenv("LLM_PROVIDER") or "").strip().lower()
    if provider != "gemini":
        return None

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        return None

    return GeminiProvider(api_key=api_key, model=os.getenv("GEMINI_MODEL"))

