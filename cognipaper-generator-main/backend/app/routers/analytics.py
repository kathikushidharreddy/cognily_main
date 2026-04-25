from __future__ import annotations

from typing import Dict, List

from fastapi import APIRouter, Depends
from sqlmodel import Session, func, select

from ..deps import get_session, get_current_user
from ..models import DifficultyLevel, GeneratedPaper, Question, SourceFile, User


router = APIRouter(tags=["analytics"], prefix="/api/analytics")


@router.get("/overview")
def get_overview(session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    """Get overview statistics for dashboard."""
    # Total questions
    total_questions = session.exec(
        select(func.count(Question.id)).where(Question.college_id == current_user.college_id)
    ).first()

    # Total source papers
    total_source_papers = session.exec(
        select(func.count(SourceFile.id)).where(SourceFile.college_id == current_user.college_id)
    ).first()

    # Total generated papers
    total_generated_papers = session.exec(
        select(func.count(GeneratedPaper.id)).where(GeneratedPaper.college_id == current_user.college_id)
    ).first()

    return {
        "total_questions": total_questions or 0,
        "total_source_papers": total_source_papers or 0,
        "total_generated_papers": total_generated_papers or 0,
    }


@router.get("/bloom-distribution")
def get_bloom_distribution(session: Session = Depends(get_session), current_user: User = Depends(get_current_user)) -> List[Dict[str, str | int]]:
    """Get bloom taxonomy distribution."""
    result = session.exec(
        select(
            Question.bloom_level,
            func.count(Question.id).label("count")
        )
        .where(Question.college_id == current_user.college_id)
        .group_by(Question.bloom_level)
    ).all()

    # Convert to list of dicts
    data = []
    for bloom_level, count in result:
        data.append({"name": bloom_level.value if hasattr(bloom_level, "value") else str(bloom_level), "value": count})

    return data


@router.get("/difficulty-distribution")
def get_difficulty_distribution(session: Session = Depends(get_session), current_user: User = Depends(get_current_user)) -> List[Dict[str, str | int]]:
    """Get difficulty distribution."""
    result = session.exec(
        select(
            Question.difficulty,
            func.count(Question.id).label("count")
        )
        .where(Question.college_id == current_user.college_id)
        .group_by(Question.difficulty)
    ).all()

    # Convert to list of dicts
    data = []
    for difficulty, count in result:
        data.append({"name": difficulty.value if hasattr(difficulty, "value") else str(difficulty), "value": count})

    return data


@router.get("/topic-distribution")
def get_topic_distribution(session: Session = Depends(get_session), current_user: User = Depends(get_current_user)) -> List[Dict[str, str | int]]:
    """Get topic distribution."""
    result = session.exec(
        select(
            Question.unit,
            func.count(Question.id).label("count")
        )
        .where(Question.college_id == current_user.college_id)
        .group_by(Question.unit)
    ).all()

    # Convert to list of dicts
    data = []
    for unit, count in result:
        data.append({"name": unit or "Unknown", "value": count})

    return data


@router.get("/question-type-distribution")
def get_question_type_distribution(session: Session = Depends(get_session), current_user: User = Depends(get_current_user)) -> List[Dict[str, str | int]]:
    """Get question type distribution."""
    result = session.exec(
        select(
            Question.question_type,
            func.count(Question.id).label("count")
        )
        .where(Question.college_id == current_user.college_id)
        .group_by(Question.question_type)
    ).all()

    # Convert to list of dicts
    data = []
    for q_type, count in result:
        data.append({"name": q_type.value if hasattr(q_type, "value") else str(q_type), "value": count})

    return data


@router.get("/recent-activity")
def get_recent_activity(session: Session = Depends(get_session), current_user: User = Depends(get_current_user)) -> List[Dict]:
    """Get recent activity summary."""
    # Recent uploads
    recent_uploads = session.exec(
        select(SourceFile)
        .where(SourceFile.college_id == current_user.college_id)
        .order_by(SourceFile.created_at.desc())
        .limit(5)
    ).all()

    # Recent generated papers
    recent_papers = session.exec(
        select(GeneratedPaper)
        .where(GeneratedPaper.college_id == current_user.college_id)
        .order_by(GeneratedPaper.created_at.desc())
        .limit(5)
    ).all()

    activity = []

    for upload in recent_uploads:
        activity.append({
            "type": "upload",
            "title": f"Uploaded {upload.filename}",
            "timestamp": upload.created_at.isoformat() if upload.created_at else None,
            "details": f"{upload.questions_created or 0} questions extracted"
        })

    for paper in recent_papers:
        activity.append({
            "type": "generation",
            "title": f"Generated {paper.title}",
            "timestamp": paper.created_at.isoformat() if paper.created_at else None,
            "details": f"{len(paper.selected_questions or [])} questions"
        })

    # Sort by timestamp descending
    activity.sort(key=lambda x: x["timestamp"] or "", reverse=True)
    return activity[:10]  # Return top 10 most recent activities