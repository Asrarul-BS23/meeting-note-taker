from __future__ import annotations

import logging

import numpy as np

logger = logging.getLogger(__name__)

SIMILARITY_THRESHOLD = 0.75
MIN_AUDIO_SECONDS = 0.5
SAMPLE_RATE = 16_000
MIN_SAMPLES = int(SAMPLE_RATE * MIN_AUDIO_SECONDS)

try:
    from resemblyzer import VoiceEncoder, preprocess_wav
    _RESEMBLYZER_AVAILABLE = True
except ImportError:
    _RESEMBLYZER_AVAILABLE = False
    logger.warning(
        "resemblyzer not installed — all segments will be labelled SPEAKER_00. "
        "Install Microsoft C++ Build Tools then: pip install resemblyzer"
    )


class Diarizer:
    def __init__(self) -> None:
        self._encoder = None
        self._speakers: dict[str, np.ndarray] = {}
        self._speaker_count = 0
        self._last_label = "SPEAKER_00"

        if _RESEMBLYZER_AVAILABLE:
            logger.info("Loading resemblyzer VoiceEncoder…")
            self._encoder = VoiceEncoder()
            logger.info("Diarizer ready.")
        else:
            logger.info("Diarizer running in stub mode (single speaker).")

    def identify_speaker(self, audio: np.ndarray) -> str:
        if self._encoder is None:
            return "SPEAKER_00"

        if len(audio) < MIN_SAMPLES:
            return self._last_label

        try:
            wav = preprocess_wav(audio, source_sr=SAMPLE_RATE)
            if len(wav) < MIN_SAMPLES:
                return self._last_label
            embedding = self._encoder.embed_utterance(wav)
        except Exception as exc:
            logger.warning("Resemblyzer embed failed: %s", exc)
            return self._last_label

        best_label: str | None = None
        best_sim = -1.0

        for label, known_emb in self._speakers.items():
            norm = np.linalg.norm(embedding) * np.linalg.norm(known_emb)
            if norm == 0:
                continue
            sim = float(np.dot(embedding, known_emb) / norm)
            if sim > best_sim:
                best_sim = sim
                best_label = label

        if best_label is None or best_sim < SIMILARITY_THRESHOLD:
            label = f"SPEAKER_{self._speaker_count:02d}"
            self._speaker_count += 1
            self._speakers[label] = embedding
        else:
            self._speakers[best_label] = (self._speakers[best_label] + embedding) / 2
            label = best_label

        self._last_label = label
        return label

    def reset(self) -> None:
        self._speakers.clear()
        self._speaker_count = 0
        self._last_label = "SPEAKER_00"
