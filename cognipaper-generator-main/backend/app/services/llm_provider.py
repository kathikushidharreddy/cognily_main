from __future__ import annotations

from typing import Dict, List, Optional, Protocol

from ..utils.parser import QuestionDraft


class LLMProvider(Protocol):
    def extract_questions(self, *, text: str, subject: str, unit: str) -> List[QuestionDraft]:
        ...

    def select_question_ids(
        self,
        *,
        pool: List[Dict],
        total_marks: int,
        units: List[str],
        number_of_questions: int,
        difficulty_distribution: Optional[Dict[str, int]] = None,
    ) -> List[int]:
        ...

    def generate_question(self, prompt: str) -> Optional[str]:
        """Generate a single question based on the prompt."""
        ...

    def verify_paper(self, paper_summary: str) -> Optional[str]:
        """Verify and provide feedback on a generated paper."""
        ...

    def assign_topic_and_unit(self, *, document_text: str, filename: str, subject: str) -> Dict[str, str]:
        """Use AI to analyze document and assign topic name and unit number."""
        ...

    def cross_verify_bloom_difficulty(self, *, question_text: str, marks: int, model_bloom: str, model_difficulty: str) -> Dict[str, str]:
        """Use AI to cross-verify bloom level and difficulty assigned by models."""
        ...

    def assess_repetition_frequency(self, *, question_text: str, session) -> Dict[str, any]:
        """Assess repetition frequency and recent usage of a question."""
        ...

