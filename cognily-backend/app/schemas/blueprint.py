from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime

class BlueprintCreate(BaseModel):
    name: str = "My Blueprint"
    subject: Optional[str] = None
    blueprint_json: Any

class BlueprintOut(BaseModel):
    id: int
    name: str
    subject: Optional[str]
    blueprint_json: Any
    college_id: int
    created_at: datetime

    class Config:
        from_attributes = True
