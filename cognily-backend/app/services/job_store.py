"""
In-memory job store for upload/extraction tracking.
Each job tracks per-file status and extracted previews.
"""
import uuid
from typing import Dict, Any

_jobs: Dict[str, Dict[str, Any]] = {}

def create_job(file_ids: list) -> str:
    job_id = str(uuid.uuid4())
    _jobs[job_id] = {
        "status": "processing",
        "progress": 0,
        "message": "Starting extraction...",
        "file_statuses": {str(fid): "pending" for fid in file_ids},
        "extracted_preview": [],
        "summary": {},
    }
    return job_id

def get_job(job_id: str) -> Dict[str, Any]:
    return _jobs.get(job_id)

def update_job(job_id: str, **kwargs):
    if job_id in _jobs:
        _jobs[job_id].update(kwargs)

def set_file_status(job_id: str, file_id: str, status: str):
    if job_id in _jobs:
        _jobs[job_id]["file_statuses"][file_id] = status
