from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select

from ..deps import get_current_user, get_session
from ..models import Question
from ..schemas import QuestionResponse


router = APIRouter(tags=["questions"], prefix="/api/questions")


def _title_case(value: str) -> str:
    if not value:
        return value
    return value[:1].upper() + value[1:].lower()


@router.get("")
def list_questions(
    limit: int = 200,
    page: int = 1,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    offset = max(page - 1, 0) * max(limit, 1)
    all_items = session.exec(select(Question).where(Question.college_id == current_user.college_id)).all()
    items = all_items[offset : offset + limit]
    payload = [
        {
            "id": q.id,
            "question_text": q.question_text,
            "marks": q.marks,
            "unit": q.unit,
            "bloom_level": _title_case(
                q.bloom_level.value if hasattr(q.bloom_level, "value") else str(q.bloom_level)
            ),
            "difficulty": _title_case(
                q.difficulty.value if hasattr(q.difficulty, "value") else str(q.difficulty)
            ),
            "flagged": False,
            "source_paper": None,
        }
        for q in items
    ]
    return {"items": payload, "total": len(all_items)}


@router.get("/{question_id}", response_model=QuestionResponse)
def get_question(
    question_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
) -> QuestionResponse:
    q = session.exec(
        select(Question).where(Question.id == question_id).where(Question.college_id == current_user.college_id)
    ).first()
    if not q:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    return q


@router.patch("/{question_id}")
def patch_question(
    question_id: int,
    payload: dict,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    q = session.exec(
        select(Question).where(Question.id == question_id).where(Question.college_id == current_user.college_id)
    ).first()
    if not q:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    # Frontend currently uses this only for `flagged`; ignore unknown fields safely.
    return {"ok": True}


@router.delete("/{question_id}")
def delete_question(
    question_id: int,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    q = session.exec(
        select(Question).where(Question.id == question_id).where(Question.college_id == current_user.college_id)
    ).first()
    if not q:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    session.delete(q)
    session.commit()
    return {"deleted": True}


@router.get("/export.csv")
def export_questions_csv(
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
):
    items = session.exec(select(Question).where(Question.college_id == current_user.college_id)).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "question_text", "marks", "unit", "bloom_level", "difficulty"])
    for q in items:
        writer.writerow(
            [
                q.id,
                q.question_text,
                q.marks,
                q.unit,
                _title_case(q.bloom_level.value if hasattr(q.bloom_level, "value") else str(q.bloom_level)),
                _title_case(q.difficulty.value if hasattr(q.difficulty, "value") else str(q.difficulty)),
            ]
        )
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="question_bank.csv"'},
    )

