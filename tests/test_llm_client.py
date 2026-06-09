from __future__ import annotations

import logging

from litellm.exceptions import Timeout

from src.llm import client as llm_client
from src.llm.client import LLMClient
from src.models.messages import HelpResponse


def test_new_model_overrides_route_to_expected_vectorengine_keys(monkeypatch) -> None:
    monkeypatch.setenv("VECTORENGINE_API_KEY_OPENAI", "openai-key")
    monkeypatch.setenv("VECTORENGINE_API_KEY_CLAUDE", "claude-key")
    monkeypatch.setenv("VECTORENGINE_API_KEY_DEEPSEEK", "deepseek-key")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "legacy-deepseek-key")

    cases = [
        (
            "gpt-5.5-high",
            "openai/gpt-5.5-high",
            "https://api.vectorengine.ai/v1",
            "openai-key",
        ),
        (
            "claude-opus-4-7",
            "anthropic/claude-opus-4-7",
            "https://api.vectorengine.ai",
            "claude-key",
        ),
        (
            "deepseek-v4-pro",
            "openai/deepseek-v4-pro",
            "https://api.vectorengine.ai/v1",
            "deepseek-key",
        ),
    ]

    for override, model_id, api_base, api_key in cases:
        client = LLMClient(agent_name="interviewer", model_override=override)

        assert client.model_id == model_id
        assert client.api_base == api_base
        assert client.api_key == api_key


def test_helper_default_routes_to_vectorengine_deepseek_v4_pro(monkeypatch) -> None:
    monkeypatch.setenv("VECTORENGINE_API_KEY_DEEPSEEK", "deepseek-key")

    client = LLMClient(agent_name="helper")

    assert client.model_id == "openai/deepseek-v4-pro"
    assert client.api_base == "https://api.vectorengine.ai/v1"
    assert client.api_key == "deepseek-key"
    assert client.timeout == 60


def test_orchestrator_default_routes_to_official_deepseek_v4_pro(monkeypatch) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "official-deepseek-key")

    client = LLMClient(agent_name="orchestrator")

    assert client.model_id == "deepseek/deepseek-v4-pro"
    assert client.api_base is None
    assert client.api_key == "official-deepseek-key"
    assert client.timeout == 120


def test_complete_logs_retryable_error_context_without_api_key(
    monkeypatch,
    caplog,
) -> None:
    monkeypatch.setenv("VECTORENGINE_API_KEY_GEMINI", "sk-test-secret")
    monkeypatch.setattr(llm_client.time, "sleep", lambda _: None)
    calls: list[dict] = []

    class Message:
        content = "ok"

    class Choice:
        finish_reason = "stop"
        message = Message()

    class Response:
        choices = [Choice()]

    def fake_completion(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise Timeout(
                message="Request timed out with sk-test-secret.",
                model=kwargs["model"],
                llm_provider="openai",
            )
        return Response()

    monkeypatch.setattr(llm_client.litellm, "completion", fake_completion)

    client = LLMClient(agent_name="interviewer")
    with caplog.at_level(logging.WARNING):
        result = client.complete([{"role": "user", "content": "hello"}])

    assert result == "ok"
    assert len(calls) == 2
    assert "agent=interviewer" in caplog.text
    assert "model=openai/gemini-3.1-pro-preview" in caplog.text
    assert "api_base=https://api.vectorengine.ai/v1" in caplog.text
    assert "error=Timeout" in caplog.text
    assert "sk-test-secret" not in caplog.text
    assert "<redacted>" in caplog.text


def test_litellm_debug_env_enables_debug_logging(monkeypatch) -> None:
    monkeypatch.setenv("LITELLM_DEBUG", "1")
    monkeypatch.setattr(llm_client, "_LITELLM_DEBUG_ENABLED", False)
    debug_calls: list[bool] = []

    class Message:
        content = "ok"

    class Choice:
        finish_reason = "stop"
        message = Message()

    class Response:
        choices = [Choice()]

    monkeypatch.setattr(
        llm_client.litellm,
        "_turn_on_debug",
        lambda: debug_calls.append(True),
    )
    monkeypatch.setattr(llm_client.litellm, "completion", lambda **kwargs: Response())

    client = LLMClient(agent_name="interviewer")
    assert client.complete([{"role": "user", "content": "hello"}]) == "ok"
    assert debug_calls == [True]


def test_complete_structured_retries_with_higher_max_tokens_on_truncation(monkeypatch) -> None:
    client = LLMClient(agent_name="helper")
    calls: list[dict] = []
    responses = [
        '{"perfect_answer":"我会先确认上下文"',
        '{"perfect_answer":"我会先确认上下文","analysis":"先判断面试官到底在考察实现细节还是取舍。","key_points":["先回答结论","补一个真实例子","留一个追问钩子"]}',
    ]
    finish_reasons = ["length", "stop"]

    def fake_complete(
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
        stream: bool = False,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str:
        assert json_mode is True
        assert stream is False
        idx = len(calls)
        calls.append({"messages": messages, "max_tokens": max_tokens})
        client._last_finish_reason = finish_reasons[idx]
        return responses[idx]

    monkeypatch.setattr(client, "complete", fake_complete)

    result = client.complete_structured(
        [{"role": "user", "content": "请输出帮助回答"}],
        HelpResponse,
    )

    assert result.perfect_answer == "我会先确认上下文"
    assert len(calls) == 2
    assert calls[0]["max_tokens"] == 4096
    assert calls[1]["max_tokens"] == 8192
    assert calls[1]["messages"][-1]["role"] == "user"
    assert "truncated" in calls[1]["messages"][-1]["content"].lower()


def test_complete_structured_accepts_fenced_json_without_retry(monkeypatch) -> None:
    client = LLMClient(agent_name="helper")
    calls: list[dict] = []

    def fake_complete(
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
        stream: bool = False,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str:
        calls.append({"messages": messages, "max_tokens": max_tokens})
        client._last_finish_reason = "stop"
        return (
            "```json\n"
            '{"perfect_answer":"先给结论","analysis":"拆解考察点","key_points":["结论先行","举证","控制长度"]}\n'
            "```"
        )

    monkeypatch.setattr(client, "complete", fake_complete)

    result = client.complete_structured(
        [{"role": "user", "content": "请输出帮助回答"}],
        HelpResponse,
    )

    assert result.analysis == "拆解考察点"
    assert len(calls) == 1


def test_complete_structured_repairs_unescaped_quotes_in_string_values(monkeypatch) -> None:
    client = LLMClient(agent_name="helper")
    calls: list[dict] = []
    responses = [
        (
            '{"perfect_answer":"这个问题的关键不在于区分"同名但职责不同"和"同名且实现等价"'
            '这两种情况。","analysis":"先拆目标","key_points":["AST","依赖图","职责判断"]}'
        ),
        (
            '{"perfect_answer":"这个问题的关键不在于区分「同名但职责不同」和「同名且实现等价」'
            '这两种情况。","analysis":"先拆目标","key_points":["AST","依赖图","职责判断"]}'
        ),
    ]

    def fake_complete(
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
        stream: bool = False,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str:
        idx = len(calls)
        calls.append(
            {
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
        )
        client._last_finish_reason = "stop"
        return responses[idx]

    monkeypatch.setattr(client, "complete", fake_complete)

    result = client.complete_structured(
        [{"role": "user", "content": "请输出帮助回答"}],
        HelpResponse,
    )

    assert result.perfect_answer.endswith("这两种情况。")
    assert len(calls) == 2
    assert calls[1]["temperature"] == 0
    assert calls[1]["messages"][0]["role"] == "system"
    assert "repair invalid json" in calls[1]["messages"][0]["content"].lower()
    assert '\\"' in calls[1]["messages"][1]["content"] or "「」" in calls[1]["messages"][1]["content"]
