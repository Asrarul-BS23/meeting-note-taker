from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator

import httpx

from backend.app.services.llm.base import LLMProvider

logger = logging.getLogger(__name__)


class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str, model: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model

    @property
    def provider_label(self) -> str:
        return f"ollama:{self._model}"

    async def summarize(self, transcript: str, prompt_template: str) -> AsyncIterator[str]:
        prompt = prompt_template.replace("{transcript}", transcript)
        url = f"{self._base_url}/api/generate"
        payload = {"model": self._model, "prompt": prompt, "stream": True}

        async with httpx.AsyncClient(timeout=300) as client:
            async with client.stream("POST", url, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                        if chunk := data.get("response", ""):
                            yield chunk
                        if data.get("done"):
                            break
                    except json.JSONDecodeError:
                        logger.warning("Unparseable Ollama line: %s", line)

    async def list_models(self) -> list[str]:
        url = f"{self._base_url}/api/tags"
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            return [m["name"] for m in data.get("models", [])]
