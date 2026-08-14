from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.logging_config import setup_logging
from backend.app.routers import meetings, sessions, settings, summaries, transcripts

setup_logging()

FRONTEND_DIR = Path(__file__).parent.parent.parent / "frontend" / "public"


@asynccontextmanager
async def lifespan(app: FastAPI):
    _seed_defaults()
    _reset_stale_sessions()
    yield


def _seed_defaults() -> None:
    import json

    from backend.app.database import SessionLocal
    from backend.app.models.app_config import LLMConfig, STTConfig

    db = SessionLocal()
    try:
        if not db.query(LLMConfig).first():
            db.add(LLMConfig(
                provider_type="ollama",
                config_json=json.dumps({"base_url": "http://localhost:11434", "model": "llama3.2"}),
                is_active=True,
            ))
        if not db.query(STTConfig).first():
            db.add(STTConfig(
                provider_type="whisper-local",
                config_json=json.dumps({"model_size": "medium"}),
                is_active=True,
            ))
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def _reset_stale_sessions() -> None:
    from datetime import datetime

    from backend.app.database import SessionLocal
    from backend.app.models.meeting import MeetingInstance

    db = SessionLocal()
    try:
        stale = db.query(MeetingInstance).filter(MeetingInstance.status == "live").all()
        for inst in stale:
            inst.status = "ended"
            if inst.ended_at is None:
                inst.ended_at = datetime.utcnow()
        if stale:
            db.commit()
            logging.getLogger(__name__).warning(
                "Reset %d stale live session(s) to ended on startup", len(stale)
            )
    except Exception:
        db.rollback()
    finally:
        db.close()


app = FastAPI(
    title="Meeting Note Taker",
    version="1.0.0",
    lifespan=lifespan,
)

# Static files
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

# API routers
app.include_router(meetings.router)
app.include_router(sessions.router)
app.include_router(transcripts.router)
app.include_router(summaries.router)
app.include_router(settings.router)


# ── Frontend page routes ──────────────────────────────────────────────────────

@app.get("/")
async def serve_dashboard() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/meeting/{instance_id}")
async def serve_meeting(instance_id: int) -> FileResponse:
    return FileResponse(FRONTEND_DIR / "meeting.html")


@app.get("/history")
async def serve_history() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "history.html")


@app.get("/settings")
async def serve_settings_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "settings.html")
