from __future__ import annotations

import asyncio
import logging

from sqlalchemy.orm import Session

from backend.app.exceptions import NoActiveLLMConfigError
from backend.app.models.summary import Summary
from backend.app.repositories import config_repo, summary_repo, transcript_repo
from backend.app.services.llm.factory import llm_factory
from backend.app.ws.manager import ws_manager

logger = logging.getLogger(__name__)

_DEFAULT_PROMPT = (
    "Summarize the following meeting transcript.\n"
    "List key decisions and action items.\n\n"
    "{transcript}"
)


def get_latest(db: Session, instance_id: int) -> Summary | None:
    return summary_repo.get_latest(db, instance_id)


def list_all(db: Session, instance_id: int) -> list[Summary]:
    return summary_repo.get_all(db, instance_id)


def start_regeneration(instance_id: int, db: Session) -> None:
    if config_repo.get_active_llm(db) is None:
        raise NoActiveLLMConfigError("No active LLM configuration. Set one in Settings.")
    asyncio.create_task(run_summarization(instance_id))


async def run_summarization(instance_id: int) -> None:
    from backend.app.database import SessionLocal

    db = SessionLocal()
    try:
        segs = transcript_repo.get_segments(db, instance_id)
        if not segs:
            logger.info("No segments for instance %d; skipping summarization", instance_id)
            return

        transcript_text = "\n".join(
            f"{s.speaker_name or s.speaker_label}: {s.text}" for s in segs
        )

        cfg = config_repo.get_active_llm(db)
        if cfg is None:
            logger.warning("No active LLM config; skipping summarization for instance %d", instance_id)
            return

        provider = llm_factory(cfg)
        prompt = cfg.prompt_template or _DEFAULT_PROMPT

        summary_row = summary_repo.create(db, instance_id, content="", generated_by=provider.provider_label)

        chunks: list[str] = []
        async for chunk in provider.summarize(transcript_text, prompt):
            chunks.append(chunk)
            await ws_manager.broadcast(instance_id, {"type": "summary_chunk", "chunk": chunk})

        summary_repo.update_content(db, summary_row, "".join(chunks))
        await ws_manager.broadcast(instance_id, {"type": "summary_ready", "instance_id": instance_id})
        logger.info("Summarization complete for instance %d", instance_id)
    except Exception:
        logger.exception("Summarization error for instance %d", instance_id)
    finally:
        db.close()
