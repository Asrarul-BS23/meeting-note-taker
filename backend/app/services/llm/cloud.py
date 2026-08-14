from __future__ import annotations

import logging
from collections.abc import AsyncIterator

from backend.app.services.llm.base import LLMProvider

logger = logging.getLogger(__name__)


class CloudLLMProvider(LLMProvider):
    def __init__(self, provider: str, api_key: str, model: str, base_url: str | None = None) -> None:
        self._provider = provider
        self._api_key = api_key
        self._model = model
        self._base_url = base_url

    @property
    def provider_label(self) -> str:
        return f"{self._provider}:{self._model}"

    async def summarize(self, transcript: str, prompt_template: str) -> AsyncIterator[str]:
        import litellm

        prompt = prompt_template.replace("{transcript}", transcript)
        kwargs: dict = {
            "model": f"{self._provider}/{self._model}",
            "messages": [{"role": "user", "content": prompt}],
            "api_key": self._api_key,
            "stream": True,
        }
        if self._base_url:
            kwargs["base_url"] = self._base_url

        response = await litellm.acompletion(**kwargs)
        async for chunk in response:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content
