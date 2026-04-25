from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.question import Question
from app.models.source_file import SourceFile
from app.models.generated_paper import GeneratedPaper

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("/overview")
def overview(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    college_id = current_user.college_id
    total_questions = db.query(Question).filter(Question.college_id == college_id).count()
    total_papers = db.query(SourceFile).filter(SourceFile.college_id == college_id).count()
    total_generated = db.query(GeneratedPaper).filter(GeneratedPaper.college_id == college_id).count()
    return {
        "total_questions": total_questions,
        "total_source_papers": total_papers,
        "total_generated_papers": total_generated,
    }

@router.get("/bloom-distribution")
def bloom_distribution(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import pandas as pd
    rows = db.query(Question.bloom_level).filter(Question.college_id == current_user.college_id).all()
    levels = ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]
    data = [r[0] for r in rows if r[0]]
    if not data:
        return [{"name": l, "value": 0} for l in levels]
    s = pd.Series(data).value_counts()
    return [{"name": l, "value": int(s.get(l, 0))} for l in levels]

@router.get("/difficulty-distribution")
def difficulty_distribution(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import pandas as pd
    rows = db.query(Question.difficulty).filter(Question.college_id == current_user.college_id).all()
    levels = ["Easy", "Medium", "Hard"]
    data = [r[0] for r in rows if r[0]]
    if not data:
        return [{"name": l, "value": 0} for l in levels]
    s = pd.Series(data).value_counts()
    return [{"name": l, "value": int(s.get(l, 0))} for l in levels]

@router.get("/unit-coverage")
def unit_coverage(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import pandas as pd
    rows = db.query(Question.unit).filter(Question.college_id == current_user.college_id).all()
    data = [r[0] for r in rows if r[0]]
    if not data:
        return []
    s = pd.Series(data).value_counts().sort_index()
    return [{"name": k, "value": int(v)} for k, v in s.items()]

@router.get("/topic-distribution")
def topic_distribution(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import pandas as pd
    rows = db.query(Question.topic).filter(Question.college_id == current_user.college_id).all()
    data = [r[0] for r in rows if r[0]]
    if not data:
        return []
    s = pd.Series(data).value_counts().head(10)  # Top 10 topics
    return [{"name": k, "value": int(v)} for k, v in s.items()]

@router.get("/question-type-distribution")
def question_type_distribution(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import pandas as pd
    rows = db.query(Question.qtype).filter(Question.college_id == current_user.college_id).all()
    data = [r[0] for r in rows if r[0]]
    if not data:
        return []
    s = pd.Series(data).value_counts()
    return [{"name": k, "value": int(v)} for k, v in s.items()]

@router.get("/recent-activity")
def recent_activity(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    college_id = current_user.college_id

    # Get recent uploads
    uploads = db.query(SourceFile).filter(SourceFile.college_id == college_id).order_by(SourceFile.created_at.desc()).limit(5).all()

    # Get recent generated papers
    papers = db.query(GeneratedPaper).filter(GeneratedPaper.college_id == college_id).order_by(GeneratedPaper.created_at.desc()).limit(5).all()

    activity = []

    for upload in uploads:
        activity.append({
            "type": "upload",
            "title": f"Uploaded {upload.filename}",
            "details": f"Added {upload.question_count or 0} questions",
            "timestamp": upload.created_at.isoformat() if upload.created_at else None
        })

    for paper in papers:
        activity.append({
            "type": "generate",
            "title": f"Generated paper: {paper.title or 'Untitled'}",
            "details": f"Created {paper.question_count or 0} questions",
            "timestamp": paper.created_at.isoformat() if paper.created_at else None
        })

    # Sort by timestamp descending and take top 10
    activity.sort(key=lambda x: x["timestamp"] or "", reverse=True)
    return activity[:10]
