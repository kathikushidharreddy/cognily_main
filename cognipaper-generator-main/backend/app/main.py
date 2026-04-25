from __future__ import annotations

import os
from typing import List

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from .db import init_db, seed_demo_data
from .routers.auth import router as auth_router
from .routers.blueprints import router as blueprints_router
from .routers.ingest import router as ingest_router
from .routers.papers import router as papers_router
from .routers.questions import router as questions_router
from .routers.search import router as search_router
from .routers.analytics import router as analytics_router
from .schemas import LLMConfigResponse


def _parse_cors_origins(value: str) -> List[str]:
    if not value:
        return ["*"]
    # Accept comma-separated origins.
    origins = [o.strip() for o in value.split(",") if o.strip()]
    return origins or ["*"]


app = FastAPI(
    title="Cognily",
    version="0.1.0",
    docs_url="/docs",
    redoc_url=None,
)


cors_origins = _parse_cors_origins(os.getenv("CORS_ORIGINS", "*"))
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    seed_demo_data()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "cognily"}


@app.get("/api/system/llm", response_model=LLMConfigResponse)
def llm_config() -> LLMConfigResponse:
    provider = (os.getenv("LLM_PROVIDER") or "").strip().lower()
    model = (os.getenv("GEMINI_MODEL") or "").strip() or None
    enabled = provider == "gemini" and bool((os.getenv("GEMINI_API_KEY") or "").strip())
    return LLMConfigResponse(provider=provider or "none", enabled=enabled, model=model)


app.include_router(auth_router)
app.include_router(blueprints_router)
app.include_router(ingest_router)
app.include_router(search_router)
app.include_router(papers_router)
app.include_router(questions_router)
app.include_router(analytics_router)

