from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.db import Base

class SourceKind(str, enum.Enum):
    paper = "paper"
    material = "material"

class SourceFile(Base):
    __tablename__ = "source_files"

    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    source_kind = Column(Enum(SourceKind), nullable=False)
    file_path = Column(String, nullable=False)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    college_id = Column(Integer, ForeignKey("colleges.id"), nullable=False)
    upload_status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    college = relationship("College", back_populates="source_files")
    questions = relationship("Question", back_populates="source_file")
