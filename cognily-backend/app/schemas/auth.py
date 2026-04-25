from pydantic import BaseModel, EmailStr
from typing import Optional

class CollegeRegisterRequest(BaseModel):
    college_name: str
    college_code: str
    email: EmailStr
    password: str

class UserRegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: str = "faculty"
    college_code: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict
