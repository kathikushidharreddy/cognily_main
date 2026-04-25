from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
import io
from app.db import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.question import Question
from app.models.source_file import SourceFile
from app.schemas.question import QuestionOut, QuestionUpdate

router = APIRouter(prefix="/api/questions", tags=["questions"])

@router.get("", response_model=dict)
def list_questions(
    subject: Optional[str] = None,
    unit: Optional[str] = None,
    marks: Optional[float] = None,
    difficulty: Optional[str] = None,
    bloom_level: Optional[str] = None,
    source_file_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Question).filter(Question.college_id == current_user.college_id)
    if subject:     q = q.filter(Question.subject == subject)
    if unit:        q = q.filter(Question.unit == unit)
    if marks:       q = q.filter(Question.marks == marks)
    if difficulty:  q = q.filter(Question.difficulty == difficulty)
    if bloom_level: q = q.filter(Question.bloom_level == bloom_level)
    if source_file_id: q = q.filter(Question.source_file_id == source_file_id)

    total = q.count()
    items = q.offset((page - 1) * limit).limit(limit).all()

    result = []
    for item in items:
        source_paper = None
        if item.source_file_id:
            sf = db.query(SourceFile).filter(SourceFile.id == item.source_file_id).first()
            if sf:
                source_paper = sf.file_name
        result.append({
            "id": item.id,
            "question_text": item.question_text,
            "subject": item.subject,
            "unit": item.unit,
            "marks": item.marks,
            "part": item.part,
            "difficulty": item.difficulty,
            "bloom_level": item.bloom_level,
            "qtype": item.qtype,
            "flagged": item.flagged,
            "source_file_id": item.source_file_id,
            "source_paper": source_paper,
            "college_id": item.college_id,
            "created_at": item.created_at.isoformat(),
        })
    return {"total": total, "page": page, "limit": limit, "items": result}


@router.patch("/{question_id}")
def update_question(
    question_id: int,
    body: QuestionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Question).filter(
        Question.id == question_id,
        Question.college_id == current_user.college_id,
    ).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(q, field, value)
    db.commit()
    return {"message": "Updated"}


@router.get("/export.csv")
def export_questions_csv(
    subject: Optional[str] = None,
    unit: Optional[str] = None,
    difficulty: Optional[str] = None,
    bloom_level: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import pandas as pd
    q = db.query(Question).filter(Question.college_id == current_user.college_id)
    if subject:     q = q.filter(Question.subject == subject)
    if unit:        q = q.filter(Question.unit == unit)
    if difficulty:  q = q.filter(Question.difficulty == difficulty)
    if bloom_level: q = q.filter(Question.bloom_level == bloom_level)
    rows = [{"id": r.id, "question_text": r.question_text, "marks": r.marks,
             "unit": r.unit, "bloom_level": r.bloom_level, "difficulty": r.difficulty,
             "subject": r.subject} for r in q.all()]
    df = pd.DataFrame(rows)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(buf, media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=question_bank.csv"})
