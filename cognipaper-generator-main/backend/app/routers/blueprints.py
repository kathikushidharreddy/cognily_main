from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..deps import get_current_user, get_session, require_roles
from ..models import Blueprint, User, UserRole
from ..schemas import BlueprintCreateRequest, BlueprintListResponse, BlueprintRead, BlueprintUpdateRequest


router = APIRouter(tags=["blueprints"], prefix="/api/blueprints")


@router.post("", response_model=BlueprintRead)
def create_blueprint(
    payload: BlueprintCreateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.teacher)),
) -> BlueprintRead:
    bp = Blueprint(
        college_id=current_user.college_id,
        created_by=current_user.id,  # type: ignore[arg-type]
        name=payload.name,
        subject=payload.subject,
        blueprint_json=payload.blueprint_json,
    )
    session.add(bp)
    session.commit()
    session.refresh(bp)
    return BlueprintRead(
        id=bp.id,  # type: ignore[arg-type]
        name=bp.name,
        subject=bp.subject,
        blueprint_json=bp.blueprint_json,
    )


@router.get("", response_model=BlueprintListResponse)
def list_blueprints(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> BlueprintListResponse:
    items = session.exec(
        select(Blueprint).where(Blueprint.college_id == current_user.college_id).order_by(Blueprint.id.desc())
    ).all()
    return BlueprintListResponse(
        items=[
            BlueprintRead(
                id=bp.id,  # type: ignore[arg-type]
                name=bp.name,
                subject=bp.subject,
                blueprint_json=bp.blueprint_json,
            )
            for bp in items
        ]
    )


@router.get("/{blueprint_id}", response_model=BlueprintRead)
def get_blueprint(
    blueprint_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> BlueprintRead:
    bp = session.exec(
        select(Blueprint).where(Blueprint.id == blueprint_id).where(Blueprint.college_id == current_user.college_id)
    ).first()
    if not bp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Blueprint not found")
    return BlueprintRead(
        id=bp.id,  # type: ignore[arg-type]
        name=bp.name,
        subject=bp.subject,
        blueprint_json=bp.blueprint_json,
    )


@router.patch("/{blueprint_id}", response_model=BlueprintRead)
def update_blueprint(
    blueprint_id: int,
    payload: BlueprintUpdateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.teacher)),
) -> BlueprintRead:
    bp = session.exec(
        select(Blueprint).where(Blueprint.id == blueprint_id).where(Blueprint.college_id == current_user.college_id)
    ).first()
    if not bp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Blueprint not found")

    if payload.name is not None:
        bp.name = payload.name
    if payload.subject is not None:
        bp.subject = payload.subject
    if payload.blueprint_json is not None:
        bp.blueprint_json = payload.blueprint_json

    session.add(bp)
    session.commit()
    session.refresh(bp)
    return BlueprintRead(
        id=bp.id,  # type: ignore[arg-type]
        name=bp.name,
        subject=bp.subject,
        blueprint_json=bp.blueprint_json,
    )
