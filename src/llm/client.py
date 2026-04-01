from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import TYPE_CHECKING

import litellm
from pydantic import BaseModel

from src.llm.config import AGENT_MODEL_CONFIGS, DEFAULT_MODEL, ModelConfig

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class LLMClient:
    """Thin wrapper around litellm.completion() with per-agent model routing."""

    def __init__(self, agent_name: str | None = None) -> None:
        config: ModelConfig | None = (
            AGENT_MODEL_CONFIGS.get(agent_name) if agent_name else None
        )
        self.model_id = config.model_id if config else DEFAULT_MODEL
        self.temperature = config.temperature if config else 0.7
        self.max_tokens = config.max_tokens if config else 2048

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
        stream: bool = False,
    ) -> str | Iterator[str]:
        kwargs: dict = {
            "model": self.model_id,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": stream,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = litellm.completion(**kwargs)
        except Exception:
            logger.exception("LLM call failed, retrying once")
            response = litellm.completion(**kwargs)

        if stream:
            return self._stream_chunks(response)
        return response.choices[0].message.content

    def complete_structured(
        self,
        messages: list[dict[str, str]],
        response_model: type[BaseModel],
    ) -> BaseModel:
        raw = self.complete(messages, json_mode=True)
        assert isinstance(raw, str)
        try:
            return response_model.model_validate_json(raw)
        except Exception:
            logger.warning("JSON parse failed, retrying with hint")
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
            raw = self.complete(messages, json_mode=True)
            assert isinstance(raw, str)
            return response_model.model_validate_json(raw)

    @staticmethod
    def _stream_chunks(response) -> Iterator[str]:
        for chunk in response:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
