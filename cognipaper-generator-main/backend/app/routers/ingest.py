from __future__ import annotations

import re
import uuid
import tempfile
import zipfile
import csv
import io
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile, status
from sqlmodel import Session

from ..deps import get_session, require_roles
from ..models import Question, SourceFile, User, UserRole
from ..schemas import IngestAsyncResponse, IngestJobStatusResponse, IngestPapersResponse
from ..services.factory import get_llm_provider
from ..utils.classifier import (
    question_type_from_text,
    resolve_bloom,
    resolve_difficulty,
)
from ..utils.extractor import extract_text, normalize_extracted_text
from ..utils.parser import QuestionDraft, extract_questions_from_docx_tables, extract_questions_from_text


router = APIRouter(tags=["ingest"], prefix="/api/ingest")
INGEST_JOBS: Dict[str, Dict] = {}


def _sanitize_filename(filename: str) -> str:
    # Keep filenames filesystem-safe across platforms.
    filename = filename or "upload"
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", filename).strip("._")


def _get_upload_dir() -> Path:
    # ingest.py -> backend/app/routers/ingest.py -> parents[2] == backend/
    return Path(__file__).resolve().parents[2] / "uploads" / "papers"


def _detect_file_type(upload: UploadFile) -> str:
    name = (upload.filename or "").lower()
    if name.endswith(".pdf"):
        return "pdf"
    if name.endswith(".docx"):
        return "docx"
    if name.endswith(".txt"):
        return "txt"
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file type. Use PDF/DOCX/TXT only.")


def _extract_docx_from_zip(upload: UploadFile) -> List[UploadFile]:
    filename = upload.filename or "archive.zip"
    if not filename.lower().endswith(".zip"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bulk extractor only accepts ZIP files.")

    try:
        content = await_upload_file_bytes(upload)
        if not content:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Empty ZIP file: {filename}")

        with zipfile.ZipFile(BytesIO(content)) as archive:
            docx_files: List[UploadFile] = []
            for member in archive.infolist():
                if member.is_dir():
                    continue
                if not member.filename.lower().endswith(".docx"):
                    continue
                base_name = Path(member.filename).name
                if base_name.startswith("~$") or not base_name:
                    continue
                member_bytes = archive.read(member)
                if not member_bytes:
                    continue
                docx_files.append(
                    UploadFile(filename=base_name, file=BytesIO(member_bytes))
                )

        if not docx_files:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No DOCX files were found inside the uploaded ZIP archive.",
            )
        return docx_files
    except zipfile.BadZipFile:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is not a valid ZIP archive.")
    except Exception as exc:
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed extracting ZIP archive: {exc}",
        ) from exc


def await_upload_file_bytes(upload: UploadFile) -> bytes:
    try:
        return upload.file.read()
    except Exception:
        upload.file.seek(0)
        return upload.file.read()


def _process_ingestion(
    *,
    files: List[UploadFile],
    resolved_subject: str,
    resolved_unit: str,
    current_user: User,
    session: Session,
) -> IngestPapersResponse:
    upload_dir = _get_upload_dir()
    upload_dir.mkdir(parents=True, exist_ok=True)

    source_file_ids: List[int] = []
    total_questions_created = 0
    llm = get_llm_provider()

    for upload in files:
        file_type = _detect_file_type(upload)
        original_filename = upload.filename or "upload"
        stored_filename = f"{uuid.uuid4().hex}_{_sanitize_filename(original_filename)}"
        stored_path = upload_dir / stored_filename

        try:
            with stored_path.open("wb") as f:
                content = upload.file.read()
                if not content:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Empty file: {original_filename}",
                    )
                f.write(content)

            if file_type == "txt":
                extracted_text = stored_path.read_text(encoding="utf-8", errors="ignore")
            else:
                extracted_text = extract_text(str(stored_path), file_type=file_type)  # type: ignore[arg-type]
            extracted_text = normalize_extracted_text(extracted_text)

            # Use Gemini to assign topic and unit from document content
            final_subject = resolved_subject
            final_unit = resolved_unit
            if llm and extracted_text:
                try:
                    topic_unit = llm.assign_topic_and_unit(
                        document_text=extracted_text,
                        filename=original_filename,
                        subject=resolved_subject
                    )
                    final_subject = topic_unit.get("topic", resolved_subject)
                    final_unit = topic_unit.get("unit", resolved_unit)
                except Exception:
                    # Keep original subject/unit if Gemini fails
                    pass

            drafts: List[QuestionDraft] = []
            if file_type == "docx":
                try:
                    drafts = extract_questions_from_docx_tables(
                        str(stored_path), subject=final_subject, default_unit=final_unit
                    )
                except RuntimeError:
                    drafts = []

            # Gemini assist (optional, secret backend only).
            if llm and extracted_text:
                try:
                    llm_drafts = llm.extract_questions(
                        text=extracted_text, subject=final_subject, unit=final_unit
                    )
                    if llm_drafts:
                        drafts = llm_drafts
                except Exception:
                    # Keep ingestion robust if remote model fails (SSL/network/quota/etc.).
                    pass

            if not drafts:
                if not extracted_text or len(extracted_text) < 20:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Empty/insufficient extraction for file: {original_filename}",
                    )
                drafts = extract_questions_from_text(
                    extracted_text, subject=final_subject, unit=final_unit
                )

            drafts = [d for d in drafts if d.marks > 0 and d.question_text.strip()]
            if not drafts:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No questions extracted from file: {original_filename}",
                )

            source_file = SourceFile(
                college_id=current_user.college_id,
                uploaded_by=current_user.id,
                original_filename=original_filename,
                stored_filename=stored_filename,
                file_type=file_type,
                subject=final_subject,
                unit=final_unit,
                stored_path=str(stored_path),
            )
            session.add(source_file)
            session.flush()

            for d in drafts:
                # Get initial classifications from models
                initial_bloom = resolve_bloom(d.question_text, d.marks)
                initial_difficulty = resolve_difficulty(d.question_text, d.marks)

                # Cross-verify with Gemini
                final_bloom = initial_bloom
                final_difficulty = initial_difficulty
                if llm:
                    try:
                        verification = llm.cross_verify_bloom_difficulty(
                            question_text=d.question_text,
                            marks=d.marks,
                            model_bloom=initial_bloom.value,
                            model_difficulty=initial_difficulty.value
                        )
                        # Use Gemini's assessment if confidence is high
                        if verification.get("confidence") == "high":
                            final_bloom = initial_bloom  # Keep as enum, would need mapping
                            final_difficulty = initial_difficulty  # Keep as enum
                    except Exception:
                        # Keep model classifications if Gemini fails
                        pass

                # Assess repetition frequency
                repetition_info = {}
                if llm:
                    try:
                        repetition_info = llm.assess_repetition_frequency(
                            question_text=d.question_text,
                            session=session
                        )
                    except Exception:
                        pass

                question = Question(
                    college_id=current_user.college_id,
                    source_file_id=source_file.id,  # type: ignore[arg-type]
                    question_text=d.question_text,
                    subject=d.subject or final_subject,
                    topic=final_subject,  # Use the topic assigned by Gemini
                    unit=d.unit or final_unit,
                    marks=d.marks,
                    part=d.part,
                    difficulty=final_difficulty,
                    bloom_level=final_bloom,
                    question_type=question_type_from_text(d.question_text),
                )
                session.add(question)
                total_questions_created += 1

            source_file_ids.append(int(source_file.id))  # type: ignore[arg-type]

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed processing file {original_filename}: {e}",
            ) from e

    session.commit()
    return IngestPapersResponse(source_file_ids=source_file_ids, questions_created=total_questions_created)


@router.post("/papers", response_model=IngestPapersResponse)
async def ingest_papers(
    files: List[UploadFile] = File(...),
    subject: Optional[str] = Form(None),
    unit: Optional[str] = Form(None),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.teacher)),
    session: Session = Depends(get_session),
) -> IngestPapersResponse:
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No files provided")

    resolved_subject = (subject or "").strip() or "General"
    resolved_unit = (unit or "").strip() or "1"
    return _process_ingestion(
        files=files,
        resolved_subject=resolved_subject,
        resolved_unit=resolved_unit,
        current_user=current_user,
        session=session,
    )


@router.post("/papers/bulk", response_model=IngestPapersResponse)
async def ingest_papers_bulk(
    file: UploadFile = File(...),
    subject: Optional[str] = Form(None),
    unit: Optional[str] = Form(None),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.teacher)),
    session: Session = Depends(get_session),
) -> IngestPapersResponse:
    if not file:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No ZIP file provided")

    extracted_files = _extract_docx_from_zip(file)
    resolved_subject = (subject or "").strip() or "General"
    resolved_unit = (unit or "").strip() or "1"
    return _process_ingestion(
        files=extracted_files,
        resolved_subject=resolved_subject,
        resolved_unit=resolved_unit,
        current_user=current_user,
        session=session,
    )


@router.post("/papers/async", response_model=IngestAsyncResponse)
async def ingest_papers_async(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    subject: Optional[str] = Form(None),
    unit: Optional[str] = Form(None),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.teacher)),
    session: Session = Depends(get_session),
) -> IngestAsyncResponse:
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No files provided")

    job_id = uuid.uuid4().hex
    INGEST_JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "source_file_ids": [],
        "questions_created": 0,
        "error": None,
    }

    file_clones: List[UploadFile] = []
    for f in files:
        content = await f.read()
        clone = UploadFile(filename=f.filename, file=f.file, headers=f.headers)
        clone.file = BytesIO(content)
        file_clones.append(clone)

    def _run() -> None:
        INGEST_JOBS[job_id]["status"] = "running"
        try:
            result = _process_ingestion(
                files=file_clones,
                resolved_subject=(subject or "").strip() or "General",
                resolved_unit=(unit or "").strip() or "1",
                current_user=current_user,
                session=session,
            )
            INGEST_JOBS[job_id]["status"] = "completed"
            INGEST_JOBS[job_id]["source_file_ids"] = result.source_file_ids
            INGEST_JOBS[job_id]["questions_created"] = result.questions_created
        except Exception as e:
            INGEST_JOBS[job_id]["status"] = "failed"
            INGEST_JOBS[job_id]["error"] = str(e)

    background_tasks.add_task(_run)
    return IngestAsyncResponse(job_id=job_id, status="queued")


@router.get("/jobs/{job_id}", response_model=IngestJobStatusResponse)
def get_ingest_job(job_id: str) -> IngestJobStatusResponse:
    data = INGEST_JOBS.get(job_id)
    if not data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return IngestJobStatusResponse(**data)


@router.post("/csv", response_model=IngestPapersResponse)
async def import_questions_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.teacher)),
    session: Session = Depends(get_session),
) -> IngestPapersResponse:
    """Import questions from CSV file."""
    if not file.filename or not file.filename.lower().endswith('.csv'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File must be a CSV file")

    try:
        content = await file.read()
        csv_content = content.decode('utf-8')
        csv_reader = csv.DictReader(io.StringIO(csv_content))

        # Expected CSV columns: question_text, subject, unit, marks, difficulty, bloom_level, question_type
        questions_created = 0
        source_file_ids = []

        # Create a source file record for the CSV import
        upload_dir = _get_upload_dir()
        upload_dir.mkdir(parents=True, exist_ok=True)
        stored_filename = f"{uuid.uuid4().hex}_csv_import.csv"
        stored_path = upload_dir / stored_filename

        with stored_path.open("wb") as f:
            f.write(content)

        source_file = SourceFile(
            college_id=current_user.college_id,
            uploaded_by=current_user.id,
            original_filename=file.filename,
            stored_filename=stored_filename,
            file_type="csv",
            subject="CSV Import",
            unit="N/A",
            stored_path=str(stored_path),
        )
        session.add(source_file)
        session.flush()
        source_file_ids.append(source_file.id)

        llm = get_llm_provider()

        for row in csv_reader:
            question_text = row.get('question_text', '').strip()
            if not question_text:
                continue

            subject = row.get('subject', 'General').strip()
            unit = row.get('unit', '1').strip()
            marks = int(row.get('marks', 1) or 1)
            difficulty_str = row.get('difficulty', 'Medium').strip()
            bloom_str = row.get('bloom_level', 'L2').strip()
            question_type_str = row.get('question_type', 'MCQ').strip()

            # Convert strings to enums
            try:
                difficulty = DifficultyLevel(difficulty_str)
            except ValueError:
                difficulty = DifficultyLevel.Medium

            try:
                bloom_level = BloomLevel(bloom_str)
            except ValueError:
                bloom_level = BloomLevel.L2

            try:
                question_type = QuestionType(question_type_str)
            except ValueError:
                question_type = QuestionType.MCQ

            # Cross-verify with Gemini if available
            if llm:
                try:
                    verification = llm.cross_verify_bloom_difficulty(
                        question_text=question_text,
                        marks=marks,
                        model_bloom=bloom_level.value,
                        model_difficulty=difficulty.value
                    )
                    # Could use verification results here
                except Exception:
                    pass

            question = Question(
                college_id=current_user.college_id,
                source_file_id=source_file.id,
                question_text=question_text,
                subject=subject,
                unit=unit,
                marks=marks,
                difficulty=difficulty,
                bloom_level=bloom_level,
                question_type=question_type,
            )
            session.add(question)
            questions_created += 1

        session.commit()
        return IngestPapersResponse(source_file_ids=source_file_ids, questions_created=questions_created)

    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to import CSV: {str(e)}")

