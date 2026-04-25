from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..deps import get_current_user, get_session
from ..models import BloomLevel, DifficultyLevel, Question
from ..schemas import QuestionResponse, SearchQuestionsRequest, SearchQuestionsResponse


router = APIRouter(tags=["search"], prefix="/api/search")


@router.post("/questions", response_model=SearchQuestionsResponse)
def search_questions(
    payload: SearchQuestionsRequest,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
) -> SearchQuestionsResponse:
    statement = select(Question).where(Question.college_id == current_user.college_id)

    if payload.query:
        q = payload.query.strip()
        statement = statement.where(Question.question_text.ilike(f"%{q}%"))

    if payload.marks is not None:
        statement = statement.where(Question.marks == payload.marks)

    if payload.unit:
        statement = statement.where(Question.unit == payload.unit)

    if payload.difficulty:
        statement = statement.where(Question.difficulty == payload.difficulty)

    if payload.bloom_level:
        statement = statement.where(Question.bloom_level == payload.bloom_level)

    results = session.exec(statement).all()
    return SearchQuestionsResponse(results=results)

