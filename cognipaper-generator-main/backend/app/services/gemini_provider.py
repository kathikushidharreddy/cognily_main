from __future__ import annotations

import json
import os
import ssl
from typing import Dict, List, Optional
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import certifi

from ..utils.parser import QuestionDraft


class GeminiProvider:
    def __init__(self, *, api_key: str, model: Optional[str] = None):
        self.api_key = api_key
        primary = model or os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self.models_to_try = [m for m in [primary, "gemini-1.5-flash-001", "gemini-2.0-flash"] if m]
        self.model = primary
        # Force a stable CA bundle path in environments where system cert trust is incomplete.
        self._ssl_context = ssl.create_default_context(cafile=certifi.where())

    def _generate(self, prompt: str) -> str:
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1},
        }
        payload = {}
        last_error: Optional[Exception] = None
        for model_name in self.models_to_try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_name}:generateContent?key={self.api_key}"
            )
            req = Request(
                url,
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urlopen(req, timeout=30, context=self._ssl_context) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                    self.model = model_name
                    break
            except HTTPError as e:
                last_error = e
                if e.code == 404:
                    continue
                raise
            except Exception as e:
                last_error = e
                raise

        if not payload:
            if last_error:
                raise last_error
            return ""

        candidates = payload.get("candidates") or []
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            return ""
        return (parts[0].get("text") or "").strip()

    def extract_questions(self, *, text: str, subject: str, unit: str) -> List[QuestionDraft]:
        prompt = f"""
You are extracting exam questions from raw text.
Return ONLY JSON array.
Each item: {{"question_text": str, "marks": int, "part": str|null, "subject": str, "unit": str}}
Use subject="{subject}" and unit="{unit}" when missing.
Ignore empty/noise lines.
Text:
{text[:18000]}
"""
        raw = self._generate(prompt)
        try:
            data = json.loads(raw)
            rows: List[QuestionDraft] = []
            for item in data:
                q = str(item.get("question_text", "")).strip()
                m = int(item.get("marks", 0) or 0)
                if not q or m <= 0:
                    continue
                part = item.get("part")
                part = str(part).upper() if part else None
                rows.append(
                    QuestionDraft(
                        question_text=q,
                        marks=m,
                        part=part,
                        subject=str(item.get("subject") or subject),
                        unit=str(item.get("unit") or unit),
                    )
                )
            return rows
        except Exception:
            return []

    def select_question_ids(
        self,
        *,
        pool: List[Dict],
        total_marks: int,
        units: List[str],
        number_of_questions: int,
        difficulty_distribution: Optional[Dict[str, int]] = None,
    ) -> List[int]:
        prompt = {
            "task": "Select question IDs only",
            "constraints": {
                "total_marks": total_marks,
                "units": units,
                "number_of_questions": number_of_questions,
                "difficulty_distribution": difficulty_distribution or {},
            },
            "pool": pool[:300],
            "output": {"selected_ids": [1, 2, 3]},
        }
        raw = self._generate(json.dumps(prompt))
        try:
            parsed = json.loads(raw)
            ids = parsed.get("selected_ids") or []
            return [int(i) for i in ids]
        except Exception:
            return []

    def generate_question(self, prompt: str) -> Optional[str]:
        """Generate a single question based on the prompt."""
        full_prompt = f"""
Generate exactly one exam question based on this specification.
Return only the question text, no additional formatting or explanation.

{prompt}
"""
        try:
            response = self._generate(full_prompt)
            if response and len(response.strip()) > 10:
                return response.strip()
            return None
        except Exception:
            return None

    def verify_paper(self, paper_summary: str) -> Optional[str]:
        """Verify and provide feedback on a generated paper."""
        prompt = f"""
Analyze this generated exam paper and provide brief feedback on:
1. Balance of bloom levels and difficulty
2. Coverage of topics
3. Question quality and clarity
4. Any suggestions for improvement

Paper Summary:
{paper_summary}

Provide concise feedback (2-3 sentences):
"""
        try:
            response = self._generate(prompt)
            if response and len(response.strip()) > 10:
                return response.strip()
            return None
        except Exception:
            return None

    def assign_topic_and_unit(self, *, document_text: str, filename: str, subject: str) -> Dict[str, str]:
        """Use Gemini to analyze document and assign topic name and unit number."""
        prompt = f"""
Analyze this academic document and determine the most specific topic and unit.

Document filename: {filename}
Subject area: {subject}
Document content (first 1500 characters):
{document_text[:1500]}

Based on the content, identify:
1. The most specific topic name (e.g., "Binary Search Trees", "Photosynthesis", "Newton's Laws", "Database Normalization")
2. The unit/chapter number (e.g., "Unit 3", "Chapter 5", "Module 2", "4.2")

Return ONLY a JSON object:
{{
  "topic": "specific topic name from the document content",
  "unit": "unit/chapter number as string"
}}

If you cannot determine a specific topic, use the subject area as topic.
If you cannot determine a unit, use "1".
"""
        try:
            raw = self._generate(prompt)
            data = json.loads(raw)
            topic = str(data.get("topic", subject)).strip()
            unit = str(data.get("unit", "1")).strip()
            
            # Ensure we have meaningful values
            if not topic or topic.lower() in ['general', 'unknown', 'n/a']:
                topic = subject
            
            return {"topic": topic, "unit": unit}
        except Exception:
            return {"topic": subject, "unit": "1"}

    def cross_verify_bloom_difficulty(self, *, question_text: str, marks: int, model_bloom: str, model_difficulty: str) -> Dict[str, str]:
        """Use Gemini to cross-verify bloom level and difficulty assigned by models."""
        prompt = f"""
Analyze this exam question and verify the Bloom taxonomy level and difficulty.

Question: {question_text}
Marks: {marks}
Model-assigned Bloom level: {model_bloom}
Model-assigned Difficulty: {model_difficulty}

Return ONLY a JSON object with your assessment:
{{
  "verified_bloom": "your verified bloom level (L1-L6)",
  "verified_difficulty": "your verified difficulty (Easy/Medium/Hard)",
  "confidence": "high/medium/low",
  "reasoning": "brief explanation of your assessment"
}}

Be critical and accurate in your analysis.
"""
        try:
            raw = self._generate(prompt)
            data = json.loads(raw)
            return {
                "verified_bloom": str(data.get("verified_bloom", model_bloom)),
                "verified_difficulty": str(data.get("verified_difficulty", model_difficulty)),
                "confidence": str(data.get("confidence", "medium")),
                "reasoning": str(data.get("reasoning", ""))
            }
        except Exception:
            return {
                "verified_bloom": model_bloom,
                "verified_difficulty": model_difficulty,
                "confidence": "low",
                "reasoning": "Verification failed"
            }

    def assess_repetition_frequency(self, *, question_text: str, session) -> Dict[str, any]:
        """Assess repetition frequency and recent usage of a question."""
        # This would require database access to check usage history
        # For now, return a basic assessment
        return {
            "frequency_score": 0.5,  # 0-1 scale
            "recent_usage": "Not recently used",
            "recommendation": "Can be used"
        }

