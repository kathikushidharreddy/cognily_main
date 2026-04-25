from fastapi import APIRouter, HTTPException
from app.services import job_store

router = APIRouter(prefix="/api/jobs", tags=["jobs"])

@router.get("/{job_id}")
def get_job_status(job_id: str):
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
