from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.blueprint import Blueprint
from app.schemas.blueprint import BlueprintCreate, BlueprintOut
from typing import List

router = APIRouter(prefix="/api/blueprints", tags=["blueprints"])

@router.post("", response_model=BlueprintOut, status_code=201)
def create_blueprint(body: BlueprintCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    bp = Blueprint(
        name=body.name,
        subject=body.subject,
        blueprint_json=body.blueprint_json,
        created_by=current_user.id,
        college_id=current_user.college_id,
    )
    db.add(bp)
    db.commit()
    db.refresh(bp)
    return bp

@router.get("", response_model=List[BlueprintOut])
def list_blueprints(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Blueprint).filter(Blueprint.college_id == current_user.college_id).all()

@router.get("/{blueprint_id}", response_model=BlueprintOut)
def get_blueprint(blueprint_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    bp = db.query(Blueprint).filter(Blueprint.id == blueprint_id, Blueprint.college_id == current_user.college_id).first()
    if not bp:
        raise HTTPException(status_code=404, detail="Blueprint not found")
    return bp

@router.patch("/{blueprint_id}", response_model=BlueprintOut)
def update_blueprint(blueprint_id: int, body: BlueprintCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    bp = db.query(Blueprint).filter(Blueprint.id == blueprint_id, Blueprint.college_id == current_user.college_id).first()
    if not bp:
        raise HTTPException(status_code=404, detail="Blueprint not found")
    bp.name = body.name
    bp.subject = body.subject
    bp.blueprint_json = body.blueprint_json
    db.commit()
    db.refresh(bp)
    return bp

@router.delete("/{blueprint_id}", status_code=204)
def delete_blueprint(blueprint_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    bp = db.query(Blueprint).filter(Blueprint.id == blueprint_id, Blueprint.college_id == current_user.college_id).first()
    if not bp:
        raise HTTPException(status_code=404, detail="Blueprint not found")
    db.delete(bp)
    db.commit()
