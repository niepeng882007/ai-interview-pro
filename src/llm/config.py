from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelConfig:
    model_id: str
    temperature: float = 0.7
    max_tokens: int = 2048


# Preset profiles: switch via LLM_PROFILE env var
PROFILES: dict[str, dict[str, ModelConfig]] = {
    "production": {
        "interviewer": ModelConfig(
            model_id="anthropic/claude-sonnet-4-20250514",
            temperature=0.55,
            max_tokens=512,
        ),
        "helper": ModelConfig(
            model_id="anthropic/claude-opus-4-20250514",
            temperature=0.4,
            max_tokens=2048,
        ),
        "orchestrator": ModelConfig(
            model_id="openai/gpt-4o",
            temperature=0.2,
            max_tokens=1024,
        ),
    },
    "deepseek": {
        "interviewer": ModelConfig(
            model_id="deepseek/deepseek-chat",
            temperature=0.55,
            max_tokens=512,
        ),
        "helper": ModelConfig(
            model_id="deepseek/deepseek-chat",
            temperature=0.4,
            max_tokens=2048,
        ),
        "orchestrator": ModelConfig(
            model_id="deepseek/deepseek-chat",
            temperature=0.2,
            max_tokens=1024,
        ),
    },
}

_profile_name = os.environ.get("LLM_PROFILE", "deepseek")
AGENT_MODEL_CONFIGS: dict[str, ModelConfig] = PROFILES.get(_profile_name, PROFILES["deepseek"])
DEFAULT_MODEL = AGENT_MODEL_CONFIGS["interviewer"].model_id
