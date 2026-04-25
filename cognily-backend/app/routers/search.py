from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional
from app.db import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.question import Question

router = APIRouter(prefix="/api/search", tags=["search"])

@router.post("/questions")
def search_questions(body: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = body.get("query", "")
    marks = body.get("marks")
    unit = body.get("unit")
    difficulty = body.get("difficulty")
    bloom = body.get("bloom")
    limit = int(body.get("limit", 20))

    q = db.query(Question).filter(Question.college_id == current_user.college_id)
    if query:
        q = q.filter(Question.question_text.ilike(f"%{query}%"))
    if marks:
        q = q.filter(Question.marks == float(marks))
    if unit:
        q = q.filter(Question.unit == unit)
    if difficulty:
        q = q.filter(Question.difficulty == difficulty)
    if bloom:
        q = q.filter(Question.bloom_level == bloom)

    results = q.limit(limit).all()
    return [
        {
            "id": r.id,
            "question_text": r.question_text,
            "marks": r.marks,
            "unit": r.unit,
            "bloom_level": r.bloom_level,
            "difficulty": r.difficulty,
            "subject": r.subject,
            "flagged": r.flagged,
        }
        for r in results
    ]

@router.post("/materials")
def search_materials(body: dict, current_user: User = Depends(get_current_user)):
    # Placeholder - return empty for now
    return []
