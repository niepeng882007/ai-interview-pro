from __future__ import annotations

from src.context.static import build_resume_context
from src.context.window import get_stage_aware_window
from src.llm.client import LLMClient
from src.models.state import InterviewMessage, InterviewState, StageEnum
from src.prompts import loader

FOCUS_LABELS = {
    "architecture": "系统架构设计",
    "source_code": "源码实现细节",
    "engineering": "工程落地实践",
}

STAGE_LABELS = {
    StageEnum.STAGE_A: "Stage A - 深挖验证",
    StageEnum.STAGE_B: "Stage B - 场景考察",
    StageEnum.STAGE_C: "Stage C - 难点与反思",
}

STAGE_TEMPLATES = {
    StageEnum.STAGE_A: "interviewer_stage_a.j2",
    StageEnum.STAGE_B: "interviewer_stage_b.j2",
    StageEnum.STAGE_C: "interviewer_stage_c.j2",
}


def interviewer_node(state: InterviewState) -> dict:
    """Agent A: strict interviewer. Generates the next question."""
    client = LLMClient(agent_name="interviewer")

    resume_context = build_resume_context(
        state["resume"], state["entry_project"]
    )
    current_stage = state["current_stage"]

    # Build orchestrator hint from last evaluation
    orchestrator_hint = ""
    orch_eval = state.get("last_orchestrator_eval")
    if orch_eval:
        breadth = orch_eval.get("coverage_breadth", 5)
        depth = orch_eval.get("depth_saturation", 5)
        diminishing = orch_eval.get("diminishing_returns", 5)
        hints = []
        if breadth < 5:
            hints.append("覆盖广度不足，请展开新话题方向。")
        if depth > 7:
            hints.append("当前话题深度已饱和，请切换到新的技术点。")
        if diminishing > 6:
            hints.append("候选人回答质量在下降，尝试换一个角度或难度。")
        orchestrator_hint = " ".join(hints)

    # Build system prompt
    system_prompt = loader.render(
        "interviewer_system.j2",
        resume_context=resume_context,
        target_role=state["resume"].get("target_role", ""),
        entry_project=state["entry_project"],
        focus_area_label=FOCUS_LABELS.get(state["focus_area"], state["focus_area"]),
        current_stage_label=STAGE_LABELS.get(current_stage, str(current_stage)),
        stage_template=STAGE_TEMPLATES[current_stage],
        stage_summaries=state.get("stage_summaries", []),
        topics_covered=state.get("topics_covered", {}).get(current_stage.value, {}),
        historical_topics=state.get("examined_topics", []),
        orchestrator_hint=orchestrator_hint,
        stage_turn_count=state.get("stage_turn_count", 0),
    )

    # Build message history from stage-aware sliding window
    window = get_stage_aware_window(state.get("messages", []), current_stage)
    messages = [{"role": "system", "content": system_prompt}, *window]

    content = client.complete(messages)
    assert isinstance(content, str)

    new_msg = InterviewMessage(
        role="interviewer",
        content=content,
        stage=current_stage,
        turn_number=state.get("turn_count", 0),
    )

    return {
        "messages": [new_msg],
        "last_interviewer_message": content,
        "help_requested": False,
    }
