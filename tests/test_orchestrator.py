from __future__ import annotations

from litellm.exceptions import Timeout

from src.agents import orchestrator
from src.models.state import StageEnum


def test_orchestrator_node_defaults_to_no_transition_on_timeout(monkeypatch) -> None:
    def fake_complete(*args, **kwargs) -> str:
        raise Timeout(
            message="Request timed out.",
            model="openai/deepseek-v4-pro",
            llm_provider="openai",
        )

    monkeypatch.setattr(orchestrator.LLMClient, "complete", fake_complete)

    updates = orchestrator.orchestrator_node(
        {
            "current_stage": StageEnum.STAGE_A,
            "stage_turn_count": 3,
            "topics_covered": {},
            "messages": [],
            "probing_level_history": [],
            "project_theme": False,
            "entry_project": "",
        }
    )

    assert updates["should_transition"] is False
    assert updates["topics_covered"] == {StageEnum.STAGE_A.value: {}}
    assert updates["last_orchestrator_eval"]["probing_level"] == 0
