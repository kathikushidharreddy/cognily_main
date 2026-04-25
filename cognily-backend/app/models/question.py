from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db import Base

class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    question_text = Column(String, nullable=False)
    subject = Column(String, nullable=True)
    topic = Column(String, nullable=True)
    unit = Column(String, nullable=True)
    marks = Column(Float, nullable=True)
    part = Column(String, nullable=True)
    difficulty = Column(String, nullable=True)
    bloom_level = Column(String, nullable=True)
    qtype = Column(String, nullable=True)
    flagged = Column(Boolean, default=False)
    source_file_id = Column(Integer, ForeignKey("source_files.id"), nullable=True)
    college_id = Column(Integer, ForeignKey("colleges.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    college = relationship("College", back_populates="questions")
    source_file = relationship("SourceFile", back_populates="questions")
