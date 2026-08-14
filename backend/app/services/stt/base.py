from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass
class STTSegment:
    text: str
    start_ms: int
    end_ms: int


class STTProvider(ABC):
    @abstractmethod
    def transcribe(self, audio: np.ndarray, sample_rate: int) -> list[STTSegment]:
        ...
