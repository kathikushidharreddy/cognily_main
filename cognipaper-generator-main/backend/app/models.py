from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, Relationship, SQLModel


class UserRole(str, Enum):
    admin = "admin"
    teacher = "teacher"
    student = "student"


class DifficultyLevel(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class BloomLevel(str, Enum):
    remember = "remember"
    understand = "understand"
    apply = "apply"
    analyze = "analyze"
    evaluate = "evaluate"
    create = "create"


class QuestionType(str, Enum):
    theory = "theory"
    problem = "problem"


class College(SQLModel, table=True):
    __tablename__ = "college"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    users: List["User"] = Relationship(back_populates="college")


class User(SQLModel, table=True):
    __tablename__ = "user"

    id: Optional[int] = Field(default=None, primary_key=True)
    college_id: int = Field(foreign_key="college.id", index=True)
    name: str
    email: str = Field(index=True)
    hashed_password: str
    role: UserRole = Field(index=True)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    college: Optional[College] = Relationship(back_populates="users")


class SourceFile(SQLModel, table=True):
    __tablename__ = "source_file"

    id: Optional[int] = Field(default=None, primary_key=True)
    college_id: int = Field(foreign_key="college.id", index=True)
    uploaded_by: int = Field(foreign_key="user.id", index=True)

    original_filename: str
    stored_filename: str
    file_type: str  # "pdf" | "docx"
    subject: str
    unit: str
    stored_path: str

    created_at: datetime = Field(default_factory=datetime.utcnow)


class Question(SQLModel, table=True):
    __tablename__ = "question"

    id: Optional[int] = Field(default=None, primary_key=True)
    college_id: int = Field(index=True)
    source_file_id: int = Field(foreign_key="source_file.id", index=True)

    question_text: str
    subject: str
    topic: Optional[str] = Field(default=None, index=True)
    unit: str
    marks: int
    part: Optional[str] = Field(default=None, index=True)  # "A" | "B" | "C"...
    difficulty: DifficultyLevel = Field(index=True)
    bloom_level: BloomLevel = Field(index=True)
    question_type: QuestionType
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # NOTE: relationships are optional; keep minimal to avoid circular imports.


class GeneratedPaper(SQLModel, table=True):
    __tablename__ = "generated_paper"

    id: Optional[int] = Field(default=None, primary_key=True)
    college_id: int = Field(index=True)
    created_by: int = Field(foreign_key="user.id", index=True)

    title: str
    total_marks: int
    blueprint: Dict[str, Any] = Field(
        sa_column=Column(JSON),
        default_factory=dict,
    )
    # Store selected question summaries for fast UI rendering.
    selected_questions: List[Dict[str, Any]] = Field(
        sa_column=Column(JSON),
        default_factory=list,
    )

    created_at: datetime = Field(default_factory=datetime.utcnow)


class Blueprint(SQLModel, table=True):
    __tablename__ = "blueprint"

    id: Optional[int] = Field(default=None, primary_key=True)
    college_id: int = Field(index=True)
    created_by: int = Field(foreign_key="user.id", index=True)

    name: str
    subject: Optional[str] = Field(default=None, index=True)
    blueprint_json: Dict[str, Any] = Field(
        sa_column=Column(JSON),
        default_factory=dict,
    )

    created_at: datetime = Field(default_factory=datetime.utcnow)

