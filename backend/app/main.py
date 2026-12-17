"""FastAPI application entry point for IncidentIQ."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routes import dashboard, incidents, memory
from app.services.groq_service import GroqService
from app.services.hindsight_service import HindsightService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


settings = get_settings()
app = FastAPI(
    title="IncidentIQ API",
    description="AI-Powered Incident Response Agent with Hindsight Persistent Memory",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(incidents.router)
app.include_router(dashboard.router)
app.include_router(memory.router)


@app.get("/api/health")
async def health_check() -> dict[str, object]:
    """Return service health, Groq configuration status, and Hindsight connectivity."""
    groq_ok = GroqService().is_configured()
    hindsight_ok = await HindsightService().health_check()
    return {
        "status": "ok",
        "groq_configured": groq_ok,
        "hindsight_connected": hindsight_ok,
    }
