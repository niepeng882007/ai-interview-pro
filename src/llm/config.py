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


@dataclass(frozen=True)
class ModelRoute:
    """Routing-only config for user-selectable models (no agent behavior params)."""
    model_id: str
    api_base: str | None = None
    api_key_env: str | None = None


AGENT_MODEL_CONFIGS: dict[str, ModelConfig] = {
    "interviewer": ModelConfig(
        model_id=os.environ.get("INTERVIEWER_MODEL",
                                "openai/gemini-3.1-pro-preview"),
        temperature=0.55,
        max_tokens=2048,
        api_base=os.environ.get("INTERVIEWER_API_BASE",
                                "https://api.vectorengine.ai/v1"),
        api_key_env="VECTORENGINE_API_KEY_GEMINI",
        timeout=120,
    ),
    "helper": ModelConfig(
        model_id=os.environ.get("HELPER_MODEL", "openai/deepseek-v4-pro"),
        temperature=0.4,
        max_tokens=4096,
        api_base=os.environ.get("HELPER_API_BASE", "https://api.vectorengine.ai/v1"),
        api_key_env="VECTORENGINE_API_KEY_DEEPSEEK",
        timeout=60,
    ),
    "orchestrator": ModelConfig(
        model_id=os.environ.get("ORCHESTRATOR_MODEL",
                                "deepseek/deepseek-v4-pro"),
        temperature=0.2,
        max_tokens=1024,
        api_key_env="DEEPSEEK_API_KEY",
        timeout=120,
    ),
    "translator": ModelConfig(
        model_id=os.environ.get("TRANSLATOR_MODEL", "openai/gpt-5.4-mini"),
        temperature=0.3,
        max_tokens=1024,
        api_base=os.environ.get("TRANSLATOR_API_BASE",
                                "https://api.vectorengine.ai/v1"),
        api_key_env="VECTORENGINE_API_KEY_OPENAI",
        timeout=30,
    ),
}

DEFAULT_MODEL = AGENT_MODEL_CONFIGS["interviewer"].model_id

# ---------------------------------------------------------------------------
# User-selectable model registry (routing only, no agent behavior params)
# ---------------------------------------------------------------------------

MODEL_REGISTRY: dict[str, ModelRoute] = {
    "gemini-3.1-pro-preview": ModelRoute(
        model_id="openai/gemini-3.1-pro-preview",
        api_base="https://api.vectorengine.ai/v1",
        api_key_env="VECTORENGINE_API_KEY_GEMINI",
    ),
    "claude-opus-4-6-thinking": ModelRoute(
        model_id="anthropic/claude-opus-4-6-thinking",
        api_base="https://api.vectorengine.ai",
        api_key_env="VECTORENGINE_API_KEY_CLAUDE",
    ),
    "claude-opus-4-7": ModelRoute(
        model_id="anthropic/claude-opus-4-7",
        api_base="https://api.vectorengine.ai",
        api_key_env="VECTORENGINE_API_KEY_CLAUDE",
    ),
    "claude-sonnet-4-6-thinking": ModelRoute(
        model_id="anthropic/claude-sonnet-4-6-thinking",
        api_base="https://api.vectorengine.ai",
        api_key_env="VECTORENGINE_API_KEY_CLAUDE",
    ),
    "gpt-5.4": ModelRoute(
        model_id="openai/gpt-5.4",
        api_base="https://api.vectorengine.ai/v1",
        api_key_env="VECTORENGINE_API_KEY_OPENAI",
    ),
    "gpt-5.4-pro": ModelRoute(
        model_id="openai/gpt-5.4-pro",
        api_base="https://api.vectorengine.ai/v1",
        api_key_env="VECTORENGINE_API_KEY_OPENAI",
    ),
    "gpt-5.5-high": ModelRoute(
        model_id="openai/gpt-5.5-high",
        api_base="https://api.vectorengine.ai/v1",
        api_key_env="VECTORENGINE_API_KEY_OPENAI",
    ),
    "deepseek-chat": ModelRoute(
        model_id="deepseek/deepseek-chat",
        api_key_env="DEEPSEEK_API_KEY",
    ),
    "deepseek-v4-pro": ModelRoute(
        model_id="openai/deepseek-v4-pro",
        api_base="https://api.vectorengine.ai/v1",
        api_key_env="VECTORENGINE_API_KEY_DEEPSEEK",
    ),
}

SELECTABLE_MODELS: list[str] = list(MODEL_REGISTRY.keys())
