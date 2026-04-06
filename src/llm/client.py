from __future__ import annotations

import logging
import os
import time
from collections.abc import Iterator
from typing import TYPE_CHECKING

import litellm
from litellm.exceptions import (
    APIConnectionError,
    RateLimitError,
    ServiceUnavailableError,
    Timeout,
)
from pydantic import BaseModel

from src.llm.config import AGENT_MODEL_CONFIGS, DEFAULT_MODEL, MODEL_REGISTRY, ModelConfig

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

_RETRYABLE = (RateLimitError, ServiceUnavailableError, APIConnectionError, Timeout)


class LLMClient:
    """Thin wrapper around litellm.completion() with per-agent model routing."""

    def __init__(
        self,
        agent_name: str | None = None,
        model_override: str | None = None,
    ) -> None:
        self._agent_name = agent_name
        config: ModelConfig | None = (
            AGENT_MODEL_CONFIGS.get(agent_name) if agent_name else None
        )

        # Agent behavior params — always from agent config
        self.temperature = config.temperature if config else 0.7
        self.max_tokens = config.max_tokens if config else 2048
        self.timeout = config.timeout if config else 60

        # Routing — override from MODEL_REGISTRY if requested
        route = MODEL_REGISTRY.get(model_override) if model_override else None
        if model_override and not route:
            logger.warning(
                "model_override '%s' not in MODEL_REGISTRY, "
                "falling back to agent default (agent=%s)",
                model_override, agent_name,
            )
        if route:
            self.model_id = route.model_id
            self.api_base = route.api_base
            self.api_key = (
                os.environ.get(route.api_key_env) if route.api_key_env else None
            )
        else:
            self.model_id = config.model_id if config else DEFAULT_MODEL
            self.api_base = config.api_base if config else None
            self.api_key = (
                os.environ.get(config.api_key_env)
                if config and config.api_key_env else None
            )

        self._last_finish_reason: str | None = None

    @property
    def last_finish_reason(self) -> str | None:
        """Finish reason from the most recent non-streaming completion."""
        return self._last_finish_reason

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
        stream: bool = False,
        max_tokens: int | None = None,
    ) -> str | Iterator[str]:
        kwargs: dict = {
            "model": self.model_id,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
            "stream": stream,
            "timeout": self.timeout,
            "drop_params": True,
        }
        if self.api_base:
            kwargs["api_base"] = self.api_base
        if self.api_key:
            kwargs["api_key"] = self.api_key
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = litellm.completion(**kwargs)
        except _RETRYABLE:
            logger.warning("LLM call failed (retryable, agent=%s), retrying in 1s", self._agent_name)
            time.sleep(1)
            response = litellm.completion(**kwargs)

        if stream:
            return self._stream_chunks(response)

        choice = response.choices[0]
        self._last_finish_reason = choice.finish_reason
        if choice.finish_reason == "length":
            logger.warning(
                "LLM output truncated (agent=%s, max_tokens=%d): %s…",
                self._agent_name, kwargs["max_tokens"],
                (choice.message.content or "")[:50],
            )
        return choice.message.content

    def complete_structured(
        self,
        messages: list[dict[str, str]],
        response_model: type[BaseModel],
        *,
        max_tokens: int | None = None,
    ) -> BaseModel:
        raw = self.complete(messages, json_mode=True, max_tokens=max_tokens)
        assert isinstance(raw, str)
        try:
            return response_model.model_validate_json(raw)
        except Exception:
            logger.warning("JSON parse failed (agent=%s), retrying with hint", self._agent_name)
            messages = [
                *messages,
                {
                    "role": "assistant",
                    "content": raw,
                },
                {
                    "role": "user",
                    "content": "Your previous response was not valid JSON matching the required schema. Output ONLY the JSON object.",
                },
            ]
            raw = self.complete(messages, json_mode=True, max_tokens=max_tokens)
            assert isinstance(raw, str)
            return response_model.model_validate_json(raw)

    @staticmethod
    def _stream_chunks(response) -> Iterator[str]:
        for chunk in response:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
