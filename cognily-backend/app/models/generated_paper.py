from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db import Base

class GeneratedPaper(Base):
    __tablename__ = "generated_papers"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, default="Question Paper")
    blueprint_id = Column(Integer, ForeignKey("blueprints.id"), nullable=True)
    generated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    college_id = Column(Integer, ForeignKey("colleges.id"), nullable=False)
    paper_json = Column(JSON, nullable=False)
    metrics_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    college = relationship("College", back_populates="generated_papers")
    blueprint = relationship("Blueprint", back_populates="generated_papers")
