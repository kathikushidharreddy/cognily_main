from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db import Base

class Blueprint(Base):
    __tablename__ = "blueprints"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, default="My Blueprint")
    subject = Column(String, nullable=True)
    blueprint_json = Column(JSON, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    college_id = Column(Integer, ForeignKey("colleges.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    college = relationship("College", back_populates="blueprints")
    generated_papers = relationship("GeneratedPaper", back_populates="blueprint")
