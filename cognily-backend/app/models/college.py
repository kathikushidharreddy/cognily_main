from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db import Base

class College(Base):
    __tablename__ = "colleges"

    id = Column(Integer, primary_key=True, index=True)
    college_name = Column(String, nullable=False)
    college_code = Column(String, unique=True, nullable=False, index=True)
    email = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("User", back_populates="college")
    source_files = relationship("SourceFile", back_populates="college")
    questions = relationship("Question", back_populates="college")
    blueprints = relationship("Blueprint", back_populates="college")
    generated_papers = relationship("GeneratedPaper", back_populates="college")
