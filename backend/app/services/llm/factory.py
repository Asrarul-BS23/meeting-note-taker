from __future__ import annotations

import json

from backend.app.exceptions import NoActiveLLMConfigError
from backend.app.models.app_config import LLMConfig
from backend.app.services.llm.base import LLMProvider
from backend.app.services.llm.claude_cli import ClaudeCLIProvider
from backend.app.services.llm.cloud import CloudLLMProvider
from backend.app.services.llm.ollama import OllamaProvider


def llm_factory(config: LLMConfig) -> LLMProvider:
    cfg = json.loads(config.config_json)

    if config.provider_type == "claude-cli":
        return ClaudeCLIProvider(
            binary_path=cfg.get("binary_path", "claude"),
            extra_args=cfg.get("extra_args", []),
        )
    if config.provider_type == "ollama":
        return OllamaProvider(
            base_url=cfg.get("base_url", "http://localhost:11434"),
            model=cfg["model"],
        )
    if config.provider_type == "cloud":
        return CloudLLMProvider(
            provider=cfg["provider"],
            api_key=cfg["api_key"],
            model=cfg["model"],
            base_url=cfg.get("base_url"),
        )

    raise NoActiveLLMConfigError(f"Unknown provider_type: {config.provider_type}")
