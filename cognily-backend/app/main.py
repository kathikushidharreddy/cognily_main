from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.db import Base, engine
import app.models  # ensure all models are registered

from app.routers import auth, ingest, jobs, questions, search, blueprints, papers, analytics

# Create all tables on startup (use Alembic in production)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Cognily Backend",
    description="AI-powered question paper generation platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_ORIGIN,
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:8080",
        "http://localhost:8081",
        "http://127.0.0.1:8080",
        "http://127.0.0.1:8081",
    ],
    # Any localhost / LAN Vite port (covers [::1], odd ports, Network URLs)
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|\[::1\]|192\.168\.\d+\.\d+)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(ingest.router)
app.include_router(jobs.router)
app.include_router(questions.router)
app.include_router(search.router)
app.include_router(blueprints.router)
app.include_router(papers.router)
app.include_router(analytics.router)

@app.get("/")
def root():
    return {"status": "ok", "app": "Cognily Backend"}

@app.get("/health")
def health():
    return {"status": "healthy"}
