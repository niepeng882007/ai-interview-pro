from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelConfig:
    model_id: str
    temperature: float = 0.7
    max_tokens: int = 2048
    api_base: str | None = None
    api_key_env: str | None = None
    timeout: int = 60


AGENT_MODEL_CONFIGS: dict[str, ModelConfig] = {
    "interviewer": ModelConfig(
        model_id=os.environ.get("INTERVIEWER_MODEL", "openai/gemini-3.1-pro-preview"),
        temperature=0.55,
        max_tokens=2048,
        api_base=os.environ.get("INTERVIEWER_API_BASE", "https://api.vectorengine.ai/v1"),
        api_key_env="VECTORENGINE_API_KEY",
        timeout=60,
    ),
    "helper": ModelConfig(
        model_id=os.environ.get("HELPER_MODEL", "deepseek/deepseek-chat"),
        temperature=0.4,
        max_tokens=2048,
        timeout=60,
    ),
    "orchestrator": ModelConfig(
        model_id=os.environ.get("ORCHESTRATOR_MODEL", "deepseek/deepseek-chat"),
        temperature=0.2,
        max_tokens=1024,
        timeout=30,
    ),
    "translator": ModelConfig(
        model_id=os.environ.get("TRANSLATOR_MODEL", "openai/gpt-5.4-mini"),
        temperature=0.3,
        max_tokens=1024,
        api_base=os.environ.get("TRANSLATOR_API_BASE", "https://api.vectorengine.ai/v1"),
        api_key_env="TRANSLATOR_API_KEY",
        timeout=30,
    ),
}

DEFAULT_MODEL = AGENT_MODEL_CONFIGS["interviewer"].model_id
