import os, shutil, threading
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.db import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.source_file import SourceFile, SourceKind
from app.services import job_store, extractor
from app.config import settings

router = APIRouter(prefix="/api/ingest", tags=["ingest"])

def _run_extraction(job_id: str, files_info: list, db_url: str):
    """Background extraction thread."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    engine = create_engine(db_url)
    Sess = sessionmaker(bind=engine)
    db = Sess()
    all_questions = []
    total = len(files_info)
    for i, (file_id, file_path, file_type) in enumerate(files_info):
        job_store.set_file_status(job_id, str(file_id), "processing")
        try:
            text = extractor.extract_text(file_path, file_type)
            questions = extractor.parse_questions(text)
            all_questions.extend(questions)
            sf = db.query(SourceFile).filter(SourceFile.id == file_id).first()
            if sf:
                sf.upload_status = "done"
                db.commit()
            job_store.set_file_status(job_id, str(file_id), "done")
        except Exception as e:
            job_store.set_file_status(job_id, str(file_id), f"error: {e}")
        progress = int((i + 1) / total * 100)
        job_store.update_job(job_id, progress=progress, message=f"Processed {i+1}/{total} files")
    db.close()
    job_store.update_job(
        job_id,
        status="done",
        progress=100,
        message="Extraction complete",
        extracted_preview=all_questions[:50],
        summary={"total_extracted": len(all_questions)},
    )

@router.post("/papers")
def upload_papers(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _handle_upload(files, SourceKind.paper, "papers", db, current_user)

@router.post("/materials")
def upload_materials(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _handle_upload(files, SourceKind.material, "materials", db, current_user)

def _handle_upload(files, kind, subdir, db, current_user):
    save_dir = os.path.join(settings.UPLOAD_DIR, subdir)
    os.makedirs(save_dir, exist_ok=True)
    file_ids = []
    files_info = []
    for upload in files:
        ext = os.path.splitext(upload.filename)[1].lstrip(".").lower()
        dest = os.path.join(save_dir, upload.filename)
        with open(dest, "wb") as f:
            shutil.copyfileobj(upload.file, f)
        sf = SourceFile(
            file_name=upload.filename,
            file_type=ext,
            source_kind=kind,
            file_path=dest,
            uploaded_by=current_user.id,
            college_id=current_user.college_id,
            upload_status="processing",
        )
        db.add(sf)
        db.flush()
        file_ids.append(sf.id)
        files_info.append((sf.id, dest, ext))
    db.commit()
    job_id = job_store.create_job(file_ids)
    t = threading.Thread(target=_run_extraction, args=(job_id, files_info, settings.DATABASE_URL), daemon=True)
    t.start()
    return {"job_id": job_id, "file_count": len(file_ids)}

@router.post("/commit")
def commit_extraction(body: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.models.question import Question
    job_id = body.get("job_id")
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    # Client may send edited rows; otherwise use server-side preview from the job.
    previews = body.get("questions") or job.get("extracted_preview", [])
    count = 0
    for q in previews:
        question = Question(
            question_text=q["question_text"],
            marks=q.get("marks"),
            unit=q.get("unit"),
            part=q.get("part"),
            bloom_level=q.get("bloom_level"),
            difficulty=q.get("difficulty"),
            subject=q.get("subject"),
            topic=q.get("topic"),
            qtype=q.get("qtype"),
            college_id=current_user.college_id,
        )
        db.add(question)
        count += 1
    db.commit()
    return {"committed": count}
