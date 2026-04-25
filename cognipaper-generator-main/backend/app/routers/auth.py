from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select

from ..auth import (
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    get_password_hash,
    verify_password,
)
from ..deps import get_session, require_roles
from ..models import College, User, UserRole
from ..schemas import (
    CollegeCreateRequest,
    TokenResponse,
    UserCreateRequest,
    UserRead,
)


router = APIRouter(tags=["auth"], prefix="/api/auth")


@router.post("/register/college", response_model=UserRead)
def register_college(
    payload: CollegeCreateRequest,
    session: Session = Depends(get_session),
) -> UserRead:
    existing = session.exec(select(College).where(College.name == payload.name)).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="College already exists")

    college = College(name=payload.name)
    session.add(college)
    session.flush()  # get college.id

    hashed = get_password_hash(payload.admin_password)
    admin_user = User(
        college_id=college.id,  # type: ignore[arg-type]
        name=payload.admin_name,
        email=str(payload.admin_email).lower(),
        hashed_password=hashed,
        role=UserRole.admin,
        is_active=True,
    )
    session.add(admin_user)
    session.commit()
    session.refresh(admin_user)

    return admin_user


@router.post("/register/user", response_model=UserRead)
def register_user(
    payload: UserCreateRequest,
    current_user: User = Depends(require_roles(UserRole.admin)),
    session: Session = Depends(get_session),
) -> UserRead:
    email = str(payload.email).lower()

    if payload.role == UserRole.admin:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Admins cannot be registered via this endpoint")

    existing = session.exec(
        select(User).where(User.college_id == current_user.college_id).where(User.email == email)
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User with this email already exists")

    user = User(
        college_id=current_user.college_id,
        name=payload.name,
        email=email,
        hashed_password=get_password_hash(payload.password),
        role=payload.role,
        is_active=True,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
) -> TokenResponse:
    email = (form_data.username or "").lower().strip()
    user = session.exec(select(User).where(User.email == email)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    try:
        ok = verify_password(form_data.password, user.hashed_password)
    except Exception:
        # If stored hashes are from a different scheme (or are corrupted),
        # don't leak details; just treat as invalid credentials.
        ok = False

    if not ok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token = create_access_token(
        subject=str(user.id),
        additional_claims={
            # SQLModel + SQLite may return Enum fields as raw strings.
            "role": user.role.value if hasattr(user.role, "value") else str(user.role),
            "college_id": user.college_id,
        },
    )
    return TokenResponse(access_token=access_token, expires_in=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

