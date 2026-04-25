import os
from pathlib import Path
from typing import Optional

from sqlmodel import SQLModel, Session, create_engine, select


def _default_database_url() -> str:
    # backend/app/db.py -> backend/
    backend_dir = Path(__file__).resolve().parents[1]
    db_path = backend_dir / "cognily.db"
    return f"sqlite:///{db_path}"


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", _default_database_url())


def create_db_engine(database_url: Optional[str] = None):
    database_url = database_url or get_database_url()

    connect_args = {}
    # SQLite needs this for multithreaded FastAPI.
    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}

    return create_engine(database_url, echo=False, connect_args=connect_args)


engine = create_db_engine()


def init_db() -> None:
    # Ensure models are registered in SQLModel metadata.
    from . import models  # noqa: F401

    SQLModel.metadata.create_all(engine)


def seed_demo_data() -> None:
    """
    Creates deterministic demo accounts if they don't exist.
    Safe to run on every startup.
    """
    from .auth import get_password_hash
    from .models import College, User, UserRole

    demo_college_name = "Cognily Demo College"
    demo_password = "Demo@1234"

    with Session(engine) as session:
        college = session.exec(select(College).where(College.name == demo_college_name)).first()
        if not college:
            college = College(name=demo_college_name)
            session.add(college)
            session.flush()

        demo_users = [
            ("Demo Admin", "demo_admin@cognily.test", UserRole.admin),
            ("Demo Teacher", "demo_teacher@cognily.test", UserRole.teacher),
            ("Demo Student", "demo_student@cognily.test", UserRole.student),
        ]

        for name, email, role in demo_users:
            existing = session.exec(
                select(User).where(User.college_id == college.id).where(User.email == email)
            ).first()
            if existing:
                continue

            session.add(
                User(
                    college_id=college.id,  # type: ignore[arg-type]
                    name=name,
                    email=email,
                    hashed_password=get_password_hash(demo_password),
                    role=role,
                    is_active=True,
                )
            )

        session.commit()

