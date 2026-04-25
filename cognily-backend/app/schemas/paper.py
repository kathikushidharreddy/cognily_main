from pydantic import BaseModel
from typing import Optional, Any, List
from datetime import datetime

class GeneratePaperRequest(BaseModel):
    blueprint_json: Any
    blueprint_id: Optional[int] = None
    title: str = "Question Paper"
    locked_question_ids: Optional[List[int]] = None
    seed: Optional[int] = None

class PaperOut(BaseModel):
    id: int
    title: str
    blueprint_id: Optional[int]
    college_id: int
    paper_json: Any
    metrics_json: Optional[Any]
    created_at: datetime

    class Config:
        from_attributes = True
