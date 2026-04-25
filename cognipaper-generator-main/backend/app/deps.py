from __future__ import annotations

from typing import Callable, Generator, Iterable, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from .auth import decode_access_token
from .db import engine
from .models import User, UserRole


bearer_scheme = HTTPBearer(auto_error=False)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    # Client-side demo bypass token support.
    if credentials.credentials == "demo-bypass-token":
        demo_user = session.exec(select(User).where(User.email == "demo_admin@cognily.test")).first()
        if demo_user and demo_user.is_active:
            return demo_user
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Demo user not available")

    try:
        payload = decode_access_token(credentials.credentials)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")

    statement = select(User).where(User.id == int(user_id))
    user = session.exec(statement).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_roles(*allowed_roles: UserRole) -> Callable[[User], User]:
    allowed_set = set(allowed_roles)

    def _role_guard(current_user: User = Depends(get_current_user)) -> User:
        role = current_user.role
        # SQLite may return enum columns as raw strings.
        if not isinstance(role, UserRole):
            try:
                role = UserRole(role)
            except Exception:
                role = None

        if role not in allowed_set:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return current_user

    return _role_guard

