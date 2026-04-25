from __future__ import annotations

import random
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from ..deps import get_current_user, get_session, require_roles
from ..services.factory import get_llm_provider
from ..models import DifficultyLevel, GeneratedPaper, Question, User, UserRole
from ..schemas import GeneratedPaperRead, GeneratePaperRequest, BlueprintGenerateRequest
from ..utils.generator import PaperGenerationError, build_generated_paper_payload, generate_paper_selection
from ..utils.paper_generator import PaperGenerator


router = APIRouter(tags=["papers"], prefix="/api/papers")


@router.get("")
def list_generated_papers(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    items = session.exec(
        select(GeneratedPaper)
        .where(GeneratedPaper.college_id == current_user.college_id)
        .order_by(GeneratedPaper.id.desc())
    ).all()
    return {
        "items": [
            {
                "id": p.id,
                "title": p.title,
                "total_marks": p.total_marks,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "question_count": len(p.selected_questions or []),
            }
            for p in items
        ]
    }


@router.get("/{paper_id}", response_model=GeneratedPaperRead)
def get_generated_paper(
    paper_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> GeneratedPaperRead:
    paper = session.exec(
        select(GeneratedPaper)
        .where(GeneratedPaper.id == paper_id)
        .where(GeneratedPaper.college_id == current_user.college_id)
    ).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")
    return GeneratedPaperRead(
        id=paper.id,  # type: ignore[arg-type]
        title=paper.title,
        total_marks=paper.total_marks,
        blueprint=paper.blueprint,
        selected_questions=paper.selected_questions,
    )


@router.post("/generate", response_model=GeneratedPaperRead)
def generate_paper(
    payload: GeneratePaperRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> GeneratedPaperRead:
    # Admin/Teacher/Student can generate papers, but generation is scoped to the college.
    units = payload.units
    statement = select(Question).where(Question.college_id == current_user.college_id).where(Question.unit.in_(units))
    pool = session.exec(statement).all()
    topics = [t.strip().lower() for t in (payload.topics or []) if t and t.strip()]
    if topics:
        pool = [q for q in pool if any(t in (q.question_text or "").lower() for t in topics)]
    if not pool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No questions found for requested units")
    effective_question_count = min(payload.number_of_questions, len(pool))
    if effective_question_count <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No eligible questions available")

    selected: List[Question] = []
    marks_distribution = payload.marks_distribution or None
    if marks_distribution:
        selected_ids = set()
        selected_by_marks: List[Question] = []
        for mark, count in marks_distribution.items():
            if count <= 0:
                continue
            bucket = [q for q in pool if q.id is not None and q.id not in selected_ids and q.marks == int(mark)]
            if len(bucket) < count:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Not enough questions for {mark} marks. Needed {count}, found {len(bucket)}.",
                )
            random.shuffle(bucket)
            take = bucket[:count]
            selected_by_marks.extend(take)
            selected_ids.update(int(q.id) for q in take if q.id is not None)

        if selected_by_marks:
            selected = selected_by_marks
            effective_question_count = len(selected)

    llm = get_llm_provider()
    if llm and not selected:
        pool_payload = [
            {
                "id": q.id,
                "question_text": q.question_text,
                "unit": q.unit,
                "marks": q.marks,
                "difficulty": q.difficulty.value if hasattr(q.difficulty, "value") else str(q.difficulty),
            }
            for q in pool
            if q.id is not None
        ]
        try:
            llm_ids = llm.select_question_ids(
                pool=pool_payload,
                total_marks=payload.total_marks,
                units=units,
                number_of_questions=effective_question_count,
                difficulty_distribution=(
                    {k.value if hasattr(k, "value") else str(k): v for k, v in (payload.difficulty_distribution or {}).items()}
                    if payload.difficulty_distribution
                    else None
                ),
            )
            if llm_ids:
                by_id = {int(q.id): q for q in pool if q.id is not None}
                selected = [by_id[i] for i in llm_ids if i in by_id]
        except Exception:
            selected = []

    if not selected:
        # Fallback deterministic algorithm.
        effective_distribution = payload.difficulty_distribution
        if effective_distribution and sum(int(v) for v in effective_distribution.values()) != effective_question_count:
            effective_distribution = None
        try:
            selected = generate_paper_selection(
                pool=pool,
                total_marks=payload.total_marks,
                units=units,
                number_of_questions=effective_question_count,
                difficulty_distribution=effective_distribution,  # type: ignore[arg-type]
            )
        except PaperGenerationError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

    blueprint = {
        "request": payload.model_dump() if hasattr(payload, "model_dump") else payload.dict(),
        "algorithm": "llm_gemini_then_fallback_v1" if llm else "randomized_greedy_with_attempts_v1",
    }

    payload_data = build_generated_paper_payload(
        title=payload.title,
        total_marks=payload.total_marks,
        selected=selected,
        blueprint=blueprint,
    )

    paper = GeneratedPaper(
        college_id=current_user.college_id,
        created_by=current_user.id,
        title=payload.title,
        total_marks=payload.total_marks,
        blueprint=blueprint,
        selected_questions=payload_data["selected_questions"],  # type: ignore[assignment]
    )
    session.add(paper)
    session.commit()
    session.refresh(paper)

    return GeneratedPaperRead(
        id=paper.id,  # type: ignore[arg-type]
        title=paper.title,
        total_marks=paper.total_marks,
        blueprint=paper.blueprint,
        selected_questions=paper.selected_questions,
    )


@router.post("/generate-blueprint", response_model=GeneratedPaperRead)
def generate_paper_from_blueprint(
    payload: BlueprintGenerateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> GeneratedPaperRead:
    """
    Generate paper using ML-driven blueprint with bloom/difficulty percentages,
    sections, and topic filtering. Uses Gemini for gap filling and verification.
    """
    try:
        payload.validate_percentages()

        generator = PaperGenerator(session)
        result = generator.generate(payload.dict(), current_user.college_id)

        # Save to database
        paper_id = generator.save(result, current_user.id, current_user.college_id)

        return GeneratedPaperRead(
            id=paper_id,
            title=payload.title,
            total_marks=int(payload.total_marks),
            blueprint={
                "blueprint": payload.dict(),
                "achieved_bloom_pct": result.achieved_bloom_pct,
                "achieved_diff_pct": result.achieved_diff_pct,
                "missing_slots": len(result.missing_slots),
                "verification_feedback": getattr(result.blueprint, 'verification_feedback', None),
            },
            selected_questions=[
                {
                    "question_id": q.question_id,
                    "question_text": q.question_text,
                    "bloom": q.bloom,
                    "difficulty": q.difficulty,
                    "marks": q.marks,
                    "section": q.section,
                    "score": q.score,
                    "source": q.source,
                }
                for q in result.questions
            ],
        )

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{paper_id}/export/docx")
def export_paper_docx(
    paper_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Export generated paper as DOCX file."""
    paper = session.exec(
        select(GeneratedPaper)
        .where(GeneratedPaper.id == paper_id)
        .where(GeneratedPaper.college_id == current_user.college_id)
    ).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")

    try:
        from ..utils.docx_export import generate_docx
        file_path = generate_docx(paper)
        return FileResponse(
            file_path,
            media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            filename=f"{paper.title.replace(' ', '_')}.docx"
        )
    except ImportError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="DOCX export not available")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Export failed: {str(e)}")


@router.get("/{paper_id}/export/pdf")
def export_paper_pdf(
    paper_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Export generated paper as PDF file."""
    paper = session.exec(
        select(GeneratedPaper)
        .where(GeneratedPaper.id == paper_id)
        .where(GeneratedPaper.college_id == current_user.college_id)
    ).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")

    try:
        from ..utils.pdf_export import generate_pdf, PDF_AVAILABLE
        file_path = generate_pdf(paper)
        # If fallback is used, file will be .txt, otherwise .pdf
        is_pdf = PDF_AVAILABLE and file_path.endswith('.pdf')
        if is_pdf:
            media_type = 'application/pdf'
            filename = f"{paper.title.replace(' ', '_')}.pdf"
        else:
            media_type = 'text/plain'
            filename = f"{paper.title.replace(' ', '_')}.txt"
        return FileResponse(
            file_path,
            media_type=media_type,
            filename=filename
        )
    except ImportError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="PDF export not available")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Export failed: {str(e)}")
