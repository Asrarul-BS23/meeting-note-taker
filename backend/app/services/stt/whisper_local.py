from __future__ import annotations

import logging

import numpy as np

from backend.app.services.stt.base import STTProvider, STTSegment

logger = logging.getLogger(__name__)

# Below this RMS, treat the chunk as silence/room noise and skip transcription
# entirely rather than let Whisper hallucinate words on it.
SILENCE_RMS_THRESHOLD = 0.004


class WhisperLocalProvider(STTProvider):
    def __init__(self, model_size: str = "base") -> None:
        from faster_whisper import WhisperModel

        logger.info("Loading Whisper model: %s", model_size)
        # num_workers=2 lets CTranslate2 service the mic and loopback transcribe()
        # calls in parallel instead of queuing the second behind the first;
        # cpu_threads=3 splits the 6 physical cores evenly across those 2 workers.
        self._model = WhisperModel(
            model_size, device="cpu", compute_type="int8", cpu_threads=3, num_workers=2
        )
        logger.info("Whisper model loaded.")

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> list[STTSegment]:
        audio_f32 = audio.astype(np.float32)
        rms = float(np.sqrt(np.mean(audio_f32 ** 2)))
        logger.debug("Audio RMS=%.4f len=%d", rms, len(audio_f32))

        if rms < SILENCE_RMS_THRESHOLD:
            logger.debug("Chunk below silence threshold (RMS=%.4f) — skipping STT", rms)
            return []

        segments_iter, info = self._model.transcribe(
            audio_f32,
            beam_size=5,
            language="en",
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500, threshold=0.5),
            no_speech_threshold=0.6,
            condition_on_previous_text=False,
            compression_ratio_threshold=2.4,
            log_prob_threshold=-1.0,
        )
        results = [
            STTSegment(
                text=seg.text.strip(),
                start_ms=int(seg.start * 1000),
                end_ms=int(seg.end * 1000),
            )
            for seg in segments_iter
            if seg.text.strip()
        ]
        if not results:
            logger.debug("No speech detected (lang_prob=%.2f, rms=%.4f)", info.language_probability, rms)
        return results
