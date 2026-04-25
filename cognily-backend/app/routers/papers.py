import random
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.db import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.question import Question
from app.models.generated_paper import GeneratedPaper
from app.schemas.paper import GeneratePaperRequest, PaperOut

router = APIRouter(prefix="/api/papers", tags=["papers"])

@router.post("/generate", response_model=PaperOut, status_code=201)
def generate_paper(body: GeneratePaperRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    bp = body.blueprint_json
    locked_ids = set(body.locked_question_ids or [])
    rng = random.Random(body.seed)

    sections_out = []
    all_selected_ids = set(locked_ids)

    # Get all available questions for this college
    pool = db.query(Question).filter(Question.college_id == current_user.college_id).all()

    for section in bp.get("sections", []):
        marks_per_q = float(section.get("marks_per_question", 0))
        count = int(section.get("count", 0))
        candidates = [q for q in pool if q.marks == marks_per_q and q.id not in all_selected_ids]
        rng.shuffle(candidates)
        selected = candidates[:count]
        all_selected_ids.update(q.id for q in selected)
        sections_out.append({
            "name": section.get("name"),
            "marks_per_question": marks_per_q,
            "questions": [_q_to_dict(q) for q in selected],
        })

    # OR questions from Section B pool
    or_questions = []
    if bp.get("or_questions"):
        sec_b_marks = None
        if len(bp.get("sections", [])) > 1:
            sec_b_marks = float(bp["sections"][1].get("marks_per_question", 0))
        or_pool = [q for q in pool if (sec_b_marks is None or q.marks == sec_b_marks) and q.id not in all_selected_ids]
        rng.shuffle(or_pool)
        or_questions = [_q_to_dict(q) for q in or_pool[:2]]

    paper_json = {"sections": sections_out, "or_questions": or_questions}

    all_qs = [q for sec in sections_out for q in sec["questions"]]
    metrics_json = {
        "total_marks": sum(q["marks"] for q in all_qs if q["marks"]),
        "total_questions": len(all_qs),
        "difficulty": {
            "Easy": sum(1 for q in all_qs if q["difficulty"] == "Easy"),
            "Medium": sum(1 for q in all_qs if q["difficulty"] == "Medium"),
            "Hard": sum(1 for q in all_qs if q["difficulty"] == "Hard"),
        },
        "bloom": {level: sum(1 for q in all_qs if q["bloom_level"] == level)
                  for level in ["Remember","Understand","Apply","Analyze","Evaluate","Create"]},
    }

    paper = GeneratedPaper(
        title=body.title,
        blueprint_id=body.blueprint_id,
        generated_by=current_user.id,
        college_id=current_user.college_id,
        paper_json=paper_json,
        metrics_json=metrics_json,
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)
    return paper

@router.get("/{paper_id}", response_model=PaperOut)
def get_paper(paper_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(GeneratedPaper).filter(GeneratedPaper.id == paper_id, GeneratedPaper.college_id == current_user.college_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Paper not found")
    return p

def _q_to_dict(q: Question) -> dict:
    return {
        "id": q.id,
        "question_text": q.question_text,
        "marks": q.marks,
        "unit": q.unit,
        "bloom_level": q.bloom_level,
        "difficulty": q.difficulty,
        "subject": q.subject,
    }
