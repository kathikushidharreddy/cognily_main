from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field

from .models import BloomLevel, DifficultyLevel, QuestionType, UserRole


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class CollegeCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    admin_name: str = Field(min_length=2, max_length=200)
    admin_email: EmailStr
    admin_password: str = Field(min_length=8, max_length=200)


class UserCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)
    role: UserRole


class UserRead(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: UserRole
    college_id: int


class QuestionResponse(BaseModel):
    id: int
    question_text: str
    subject: str
    unit: str
    marks: int
    part: Optional[str] = None
    difficulty: DifficultyLevel
    bloom_level: BloomLevel
    question_type: QuestionType
    source_file_id: int


class IngestPapersResponse(BaseModel):
    source_file_ids: List[int]
    questions_created: int


class IngestAsyncResponse(BaseModel):
    job_id: str
    status: str


class IngestJobStatusResponse(BaseModel):
    job_id: str
    status: str
    source_file_ids: List[int] = []
    questions_created: int = 0
    error: Optional[str] = None


class SearchQuestionsRequest(BaseModel):
    query: Optional[str] = None
    marks: Optional[int] = None
    unit: Optional[str] = None
    difficulty: Optional[DifficultyLevel] = None
    bloom_level: Optional[BloomLevel] = None


class SearchQuestionsResponse(BaseModel):
    results: List[QuestionResponse]


class GeneratePaperRequest(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    total_marks: int = Field(gt=0, le=5000)
    units: List[str] = Field(min_length=1, max_length=100)
    number_of_questions: int = Field(gt=0, le=300)
    difficulty_distribution: Optional[Dict[DifficultyLevel, int]] = None
    topics: Optional[List[str]] = None
    marks_distribution: Optional[Dict[int, int]] = None


class SectionInput(BaseModel):
    name: str
    questions: int = Field(gt=0)
    marks_each: float = Field(gt=0)
    bloom: Optional[Dict[str, float]] = None  # section-level bloom override
    difficulty: Optional[Dict[str, float]] = None  # section-level difficulty override


class BlueprintGenerateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    subject: str
    total_marks: float = Field(gt=0)
    total_questions: int = Field(gt=0)
    bloom: Dict[str, float]  # {"L1":20,"L2":30,"L3":25,"L4":15,"L5":10}
    difficulty: Dict[str, float]  # {"Easy":40,"Medium":35,"Hard":25}
    sections: List[SectionInput]
    subject_code: Optional[str] = None
    department: Optional[str] = None
    exam_type: Optional[str] = "Regular"
    co_filter: Optional[str] = None
    year_filter: Optional[str] = None
    topics: Optional[List[str]] = None  # topic keywords for filtering
    or_questions: Optional[bool] = True  # whether to include OR questions

    def validate_percentages(self):
        bloom_total = sum(self.bloom.values())
        diff_total = sum(self.difficulty.values())
        if abs(bloom_total - 100) > 1:
            raise ValueError(f"Bloom percentages must sum to 100, got {bloom_total}")
        if abs(diff_total - 100) > 1:
            raise ValueError(f"Difficulty percentages must sum to 100, got {diff_total}")
        total_q = sum(s.questions for s in self.sections)
        if total_q != self.total_questions:
            raise ValueError(f"Section questions ({total_q}) must equal total_questions ({self.total_questions})")


class GeneratedPaperRead(BaseModel):
    id: int
    title: str
    total_marks: int
    blueprint: Dict[str, Any]
    selected_questions: List[Dict[str, Any]]


class LLMConfigResponse(BaseModel):
    provider: str
    enabled: bool
    model: Optional[str] = None


class BlueprintCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=300)
    subject: Optional[str] = None
    blueprint_json: Dict[str, Any]


class BlueprintUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=300)
    subject: Optional[str] = None
    blueprint_json: Optional[Dict[str, Any]] = None


class BlueprintRead(BaseModel):
    id: int
    name: str
    subject: Optional[str] = None
    blueprint_json: Dict[str, Any]


class BlueprintListResponse(BaseModel):
    items: List[BlueprintRead]

