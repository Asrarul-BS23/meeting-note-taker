from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator


class LLMProvider(ABC):
    @abstractmethod
    async def summarize(
        self, transcript: str, prompt_template: str
    ) -> AsyncIterator[str]:
        ...

    @property
    @abstractmethod
    def provider_label(self) -> str:
        ...
