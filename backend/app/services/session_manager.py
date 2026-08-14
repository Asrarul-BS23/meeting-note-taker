from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from sqlalchemy.orm import Session as DBSession

from backend.app.database import SessionLocal
from backend.app.exceptions import (
    NoActiveSTTConfigError,
    SessionAlreadyActiveError,
    SessionNotActiveError,
)
from backend.app.repositories import config_repo, meeting_repo, transcript_repo
from backend.app.services import settings_service, summary_service
from backend.app.services.audio import CHUNK_SECONDS, AudioCapture
from backend.app.services.stt.factory import stt_factory
from backend.app.ws.manager import ws_manager

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16_000
# Diarization is paused (see planning_docs) — mic and loopback are merged
# into a single undifferentiated transcript stream.
MERGED_SPEAKER_LABEL = "Speaker"


@dataclass
class _ActiveSession:
    instance_id: int
    audio: AudioCapture
    task: asyncio.Task
    mic_muted: bool = False


class SessionManager:
    def __init__(self) -> None:
        self._sessions: dict[int, _ActiveSession] = {}

    async def start(self, instance_id: int, db: DBSession) -> None:
        if instance_id in self._sessions:
            raise SessionAlreadyActiveError(f"Session {instance_id} is already active.")

        stt_config = config_repo.get_active_stt(db)
        if stt_config is None:
            raise NoActiveSTTConfigError("No active STT configuration found.")

        stt_provider = stt_factory(stt_config)
        audio_cfg = settings_service.get_audio_config(db)
        mic_idx = audio_cfg.get("mic_device_index")
        loopback_idx = audio_cfg.get("loopback_device_index")
        mic_gain = audio_cfg.get("mic_gain", 3.0)
        logger.info(
            "Audio config: mic_device=%s loopback_device=%s gain=%.1f",
            mic_idx, loopback_idx, mic_gain,
        )
        audio = AudioCapture(
            mic_device_index=mic_idx,
            loopback_device_index=loopback_idx,
            mic_gain=mic_gain,
        )
        audio.start()

        task = asyncio.create_task(
            self._process_loop(instance_id, audio, stt_provider)
        )
        self._sessions[instance_id] = _ActiveSession(
            instance_id=instance_id,
            audio=audio,
            task=task,
        )

        instance = meeting_repo.get_instance_by_id(db, instance_id)
        if instance:
            meeting_repo.update_instance(db, instance, status="live", started_at=datetime.utcnow())

        await ws_manager.broadcast(instance_id, {"type": "session_started", "instance_id": instance_id})
        logger.info("Session started for instance %d", instance_id)

    async def stop(self, instance_id: int, db: DBSession) -> None:
        session = self._sessions.get(instance_id)
        if not session:
            raise SessionNotActiveError(f"No active session for instance {instance_id}.")

        session.task.cancel()
        try:
            await session.task
        except asyncio.CancelledError:
            pass

        session.audio.stop()
        del self._sessions[instance_id]

        instance = _get_instance(db, instance_id)
        meeting_repo.update_instance(db, instance, status="ended", ended_at=datetime.utcnow())

        await ws_manager.broadcast(instance_id, {"type": "session_ended", "instance_id": instance_id})
        logger.info("Session stopped for instance %d", instance_id)

        asyncio.create_task(summary_service.run_summarization(instance_id))

    def is_active(self, instance_id: int) -> bool:
        return instance_id in self._sessions

    def set_mic_muted(self, instance_id: int, muted: bool) -> None:
        session = self._sessions.get(instance_id)
        if not session:
            raise SessionNotActiveError(f"No active session for instance {instance_id}.")
        session.mic_muted = muted

    async def _process_loop(
        self,
        instance_id: int,
        audio: AudioCapture,
        stt_provider,
    ) -> None:
        loop = asyncio.get_running_loop()
        chunk_ms = int(CHUNK_SECONDS * 1000)
        mic_offset_ms = 0
        loopback_offset_ms = 0

        while True:
            mic_chunk = audio.get_mic_chunk()
            loopback_chunk = audio.get_loopback_chunk()

            if mic_chunk is None and loopback_chunk is None:
                await asyncio.sleep(0.1)
                continue

            tasks = []

            if mic_chunk is not None:
                session = self._sessions.get(instance_id)
                if not (session and session.mic_muted):
                    tasks.append(
                        self._transcribe_and_emit(
                            instance_id=instance_id,
                            stt_provider=stt_provider,
                            loop=loop,
                            chunk=mic_chunk,
                            offset_ms=mic_offset_ms,
                            speaker_label=MERGED_SPEAKER_LABEL,
                            source="mic",
                        )
                    )
                mic_offset_ms += chunk_ms

            if loopback_chunk is not None:
                tasks.append(
                    self._transcribe_and_emit(
                        instance_id=instance_id,
                        stt_provider=stt_provider,
                        loop=loop,
                        chunk=loopback_chunk,
                        offset_ms=loopback_offset_ms,
                        speaker_label=MERGED_SPEAKER_LABEL,
                        source="loopback",
                    )
                )
                loopback_offset_ms += chunk_ms

            # Run mic + loopback transcription concurrently (not one-after-another) so
            # the two inferences share the same 1.5s budget instead of doubling it.
            if tasks:
                await asyncio.gather(*tasks)

    async def _transcribe_and_emit(
        self,
        *,
        instance_id: int,
        stt_provider,
        loop: asyncio.AbstractEventLoop,
        chunk: np.ndarray,
        offset_ms: int,
        speaker_label: str,
        source: str,
    ) -> None:
        t0 = time.perf_counter()
        try:
            segments = await loop.run_in_executor(
                None, stt_provider.transcribe, chunk, SAMPLE_RATE
            )
        except Exception:
            logger.exception("STT error for instance %d (%s)", instance_id, source)
            return
        elapsed = time.perf_counter() - t0
        logger.info(
            "STT[%s] instance=%d chunk=%.1fs transcribe=%.2fs RTF=%.2f",
            source, instance_id, CHUNK_SECONDS, elapsed, elapsed / CHUNK_SECONDS,
        )

        for seg in segments:
            start_ms = offset_ms + seg.start_ms
            end_ms = offset_ms + seg.end_ms

            db = SessionLocal()
            try:
                row = transcript_repo.save_segment(
                    db,
                    instance_id=instance_id,
                    speaker_label=speaker_label,
                    speaker_name=speaker_label,
                    text=seg.text,
                    start_ms=start_ms,
                    end_ms=end_ms,
                )
                seg_id = row.id
            except Exception:
                logger.exception("DB error saving segment for instance %d", instance_id)
                seg_id = None
            finally:
                db.close()

            await ws_manager.broadcast(
                instance_id,
                {
                    "type": "segment",
                    "id": seg_id,
                    "speaker_label": speaker_label,
                    "speaker_name": speaker_label,
                    "text": seg.text,
                    "start_ms": start_ms,
                    "end_ms": end_ms,
                    "source": source,
                },
            )


def _get_instance(db: DBSession, instance_id: int):
    from backend.app.models.meeting import MeetingInstance
    return db.get(MeetingInstance, instance_id)


session_manager = SessionManager()
