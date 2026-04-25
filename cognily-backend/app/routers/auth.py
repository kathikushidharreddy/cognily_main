from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db import get_db
from app.schemas.auth import CollegeRegisterRequest, UserRegisterRequest, LoginRequest, TokenResponse
from app.models.college import College
from app.models.user import User, UserRole
from app.core.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/register-college", status_code=201)
def register_college(body: CollegeRegisterRequest, db: Session = Depends(get_db)):
    if db.query(College).filter(
        (College.college_code == body.college_code) | (College.email == body.email)
    ).first():
        raise HTTPException(status_code=409, detail="College code or email already exists")

    college = College(
        college_name=body.college_name,
        college_code=body.college_code.upper(),
        email=body.email,
    )
    db.add(college)
    db.flush()

    admin = User(
        full_name=body.college_name + " Admin",
        email=body.email,
        password_hash=hash_password(body.password),
        role=UserRole.admin,
        college_id=college.id,
    )
    db.add(admin)
    db.commit()
    return {"message": "College registered successfully", "college_code": college.college_code}


@router.post("/register-user", status_code=201)
def register_user(body: UserRegisterRequest, db: Session = Depends(get_db)):
    college = db.query(College).filter(College.college_code == body.college_code.upper()).first()
    if not college:
        raise HTTPException(status_code=404, detail="College code not found")

    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    role = UserRole.admin if body.role == "admin" else UserRole.faculty
    user = User(
        full_name=body.full_name,
        email=body.email,
        password_hash=hash_password(body.password),
        role=role,
        college_id=college.id,
    )
    db.add(user)
    db.commit()
    return {"message": "User registered successfully"}


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    college = db.query(College).filter(College.id == user.college_id).first()
    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=token,
        user={
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role.value,
            "college_id": user.college_id,
            "college_name": college.college_name if college else "",
            "college_code": college.college_code if college else "",
        }
    )
