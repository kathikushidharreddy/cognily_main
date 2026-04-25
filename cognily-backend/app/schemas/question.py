from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class QuestionOut(BaseModel):
    id: int
    question_text: str
    subject: Optional[str]
    unit: Optional[str]
    marks: Optional[float]
    part: Optional[str]
    difficulty: Optional[str]
    bloom_level: Optional[str]
    qtype: Optional[str]
    flagged: bool
    source_file_id: Optional[int]
    college_id: int
    created_at: datetime
    source_paper: Optional[str] = None  # file_name from source_file

    class Config:
        from_attributes = True

class QuestionUpdate(BaseModel):
    question_text: Optional[str] = None
    subject: Optional[str] = None
    unit: Optional[str] = None
    marks: Optional[float] = None
    difficulty: Optional[str] = None
    bloom_level: Optional[str] = None
    qtype: Optional[str] = None
    flagged: Optional[bool] = None
