from __future__ import annotations

import json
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
_STRUCTURED_MAX_RETRIES = 3
_STRUCTURED_RETRY_FLOOR = 4096
_STRUCTURED_RETRY_CEILING = 8192
_TRUTHY_ENV_VALUES = {"1", "true", "yes", "on"}
_LITELLM_DEBUG_ENABLED = False


class StructuredOutputError(RuntimeError):
    """Raised when the model repeatedly fails to return valid structured output."""

    def __init__(
        self,
        *,
        agent_name: str | None,
        response_model: type[BaseModel],
        finish_reason: str | None,
        raw: str,
        cause: Exception | None = None,
    ) -> None:
        preview = raw.strip().replace("\n", " ")[:200]
        reason = finish_reason or "unknown"
        message = (
            f"Structured output validation failed for {response_model.__name__} "
            f"(agent={agent_name or 'unknown'}, finish_reason={reason}). "
            f"Raw preview: {preview}"
        )
        super().__init__(message)
        self.__cause__ = cause


def _normalise_json_candidate(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    if text.startswith("{") and text.endswith("}"):
        return text

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and start < end:
        return text[start : end + 1].strip()
    return text


def _looks_truncated_json(raw: str) -> bool:
    text = _normalise_json_candidate(raw).rstrip()
    return bool(text) and text.startswith("{") and (
        not text.endswith("}") or text.count("{") > text.count("}")
    )


def _expand_structured_max_tokens(current: int) -> int:
    return min(
        max(current * 2, _STRUCTURED_RETRY_FLOOR),
        _STRUCTURED_RETRY_CEILING,
    )


def _maybe_enable_litellm_debug() -> None:
    global _LITELLM_DEBUG_ENABLED
    if _LITELLM_DEBUG_ENABLED:
        return
    if os.environ.get("LITELLM_DEBUG", "").lower() not in _TRUTHY_ENV_VALUES:
        return
    litellm._turn_on_debug()
    _LITELLM_DEBUG_ENABLED = True


def _safe_error_message(exc: Exception, api_key: str | None) -> str:
    message = str(exc)
    if api_key:
        message = message.replace(api_key, "<redacted>")
    return message


def _build_structured_repair_messages(
    response_model: type[BaseModel],
    invalid_json: str,
    error: Exception,
) -> list[dict[str, str]]:
    schema_json = json.dumps(
        response_model.model_json_schema(),
        ensure_ascii=False,
        indent=2,
    )
    return [
        {
            "role": "system",
            "content": (
                "You repair invalid JSON into valid JSON matching a target schema. "
                "Preserve the original meaning as much as possible. "
                "Output ONLY one JSON object and nothing else."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Target model: {response_model.__name__}\n\n"
                f"JSON schema:\n{schema_json}\n\n"
                f"Validation error:\n{error}\n\n"
                "Rules:\n"
                "- Output exactly one valid JSON object.\n"
                "- Keep the required keys and data types from the schema.\n"
                '- If a string value needs quotation marks inside it, escape them as \\" or replace them with Chinese quotes 「」.\n'
                "- Do not use markdown fences.\n"
                "- Do not add commentary.\n\n"
                f"Invalid JSON to repair:\n{invalid_json}"
            ),
        },
    ]


def _build_structured_retry_messages(
    base_messages: list[dict[str, str]],
    raw: str,
    response_model: type[BaseModel],
    error: Exception,
    *,
    truncated: bool,
) -> list[dict[str, str]]:
    if truncated:
        return [
            *base_messages,
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": (
                    f"Your previous response for {response_model.__name__} was truncated or malformed. "
                    "Return ONLY one valid JSON object matching the required schema. "
                    'If a string value needs quotation marks inside it, escape them as \\" or replace them with Chinese quotes 「」. '
                    f"Validation error: {error}. "
                    "Do not use markdown fences or commentary."
                ),
            },
        ]
    return _build_structured_repair_messages(
        response_model,
        invalid_json=_normalise_json_candidate(raw),
        error=error,
    )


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
        temperature: float | None = None,
    ) -> str | Iterator[str]:
        _maybe_enable_litellm_debug()
        kwargs: dict = {
            "model": self.model_id,
            "messages": messages,
            "temperature": self.temperature if temperature is None else temperature,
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
        except _RETRYABLE as exc:
            logger.warning(
                "LLM call failed (retryable, agent=%s, model=%s, api_base=%s, "
                "api_key_present=%s, error=%s: %s), retrying in 1s",
                self._agent_name,
                self.model_id,
                self.api_base or "<provider-default>",
                bool(self.api_key),
                exc.__class__.__name__,
                _safe_error_message(exc, self.api_key),
            )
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
        base_messages = list(messages)
        attempt_max_tokens = max_tokens or self.max_tokens
        raw = self.complete(
            base_messages,
            json_mode=True,
            max_tokens=attempt_max_tokens,
        )
        assert isinstance(raw, str)
        last_error: Exception | None = None

        for attempt in range(_STRUCTURED_MAX_RETRIES):
            candidate = _normalise_json_candidate(raw)
            try:
                return response_model.model_validate_json(candidate)
            except Exception as exc:
                last_error = exc
                truncated = (
                    self.last_finish_reason == "length"
                    or _looks_truncated_json(raw)
                )
                logger.warning(
                    "JSON parse failed (agent=%s, attempt=%d/%d, truncated=%s, max_tokens=%d): %s",
                    self._agent_name,
                    attempt + 1,
                    _STRUCTURED_MAX_RETRIES,
                    truncated,
                    attempt_max_tokens,
                    exc,
                )
                if attempt == _STRUCTURED_MAX_RETRIES - 1:
                    break

                if truncated:
                    next_max_tokens = _expand_structured_max_tokens(attempt_max_tokens)
                else:
                    next_max_tokens = attempt_max_tokens

                raw = self.complete(
                    _build_structured_retry_messages(
                        base_messages,
                        raw,
                        response_model,
                        exc,
                        truncated=truncated,
                    ),
                    json_mode=True,
                    max_tokens=next_max_tokens,
                    temperature=0,
                )
                assert isinstance(raw, str)
                attempt_max_tokens = next_max_tokens

        logger.error(
            "Structured output validation failed after %d attempts (agent=%s, model=%s)",
            _STRUCTURED_MAX_RETRIES,
            self._agent_name,
            self.model_id,
        )
        raise StructuredOutputError(
            agent_name=self._agent_name,
            response_model=response_model,
            finish_reason=self.last_finish_reason,
            raw=raw,
            cause=last_error,
        )

    @staticmethod
    def _stream_chunks(response) -> Iterator[str]:
        for chunk in response:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
