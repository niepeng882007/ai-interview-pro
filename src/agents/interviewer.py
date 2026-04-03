from __future__ import annotations

import logging
import re

from src.context.static import build_jd_context, build_resume_context
from src.context.window import get_stage_aware_window
from src.llm.client import LLMClient
from src.models.state import InterviewMessage, InterviewState, StageEnum
from src.prompts import loader

logger = logging.getLogger(__name__)

# Numbered/bulleted sub-questions ending with a question mark (？ or ?)
_NUMBERED_Q_RE = re.compile(
    r"(?:^|\n)\s*(?:\d+[.、)）]|[-•])\s*.*[？?]\s*$",
    re.MULTILINE,
)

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


def _check_output_quality(
    content: str, finish_reason: str | None
) -> tuple[str, str] | None:
    """Return ``(tag, retry_instruction)`` if the output needs a redo, else *None*."""
    if finish_reason == "length":
        return (
            "truncated",
            "你的输出被截断了。请用一句话（不超过80字）重新提出你的问题。"
            "不要重复之前的铺垫和分析，只输出问题本身。",
        )
    if len(_NUMBERED_Q_RE.findall(content)) >= 2:
        return (
            "multi-question",
            "你刚才的输出包含了多个编号子问题，违反了「每次只问一个问题」的规则。"
            "请只保留其中最关键的一个问题，用一句话重新提问。",
        )
    return None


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
        consecutive_l3 = orch_eval.get("consecutive_l3_turns", 0)
        hints = []
        if breadth < 5:
            hints.append("覆盖广度不足，请展开新话题方向。")
        if depth > 7:
            hints.append("当前话题深度已饱和，请切换到新的技术点。")
        if diminishing > 6:
            hints.append("候选人回答质量在下降，尝试换一个角度或难度。")

        # Hard rule: force topic switch after 3+ consecutive L3 turns
        if consecutive_l3 >= 3:
            hints.append(
                "⚠️ 强制指令：你已在 L3 层级连续追问 %d 轮，候选人的能力边界已清晰。"
                "你必须立即切换到一个全新的技术话题，不得继续在当前话题上追问。" % consecutive_l3
            )

        # Detect topic tunneling: only 1 topic covered after 5+ turns
        stage_topics = state.get("topics_covered", {}).get(
            state["current_stage"].value, {}
        )
        stage_turn = state.get("stage_turn_count", 0)
        if stage_turn >= 5 and len(stage_topics) <= 1:
            hints.append(
                "⚠️ 话题隧道警告：本阶段已进行 %d 轮但仅覆盖 %d 个话题。"
                "你必须切换到候选人简历中的其他技术点。" % (stage_turn, len(stage_topics))
            )

        orchestrator_hint = " ".join(hints)

    # Extract probing level from last orchestrator evaluation
    current_probing_level = orch_eval.get("probing_level", 0) if orch_eval else 0
    last_question_intent = orch_eval.get("question_intent", "") if orch_eval else ""

    # Build JD context
    jd_text = state.get("jd_text", "")
    jd_context = build_jd_context(jd_text) if jd_text else ""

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
        current_probing_level=current_probing_level,
        last_question_intent=last_question_intent,
        jd_context=jd_context,
        project_theme=state.get("project_theme", False),
    )

    # Build message history from stage-aware sliding window
    window = get_stage_aware_window(state.get("messages", []), current_stage)
    if not window:
        # First question: Anthropic requires at least one user message
        window = [{"role": "user", "content": "请开始面试。"}]
    messages = [{"role": "system", "content": system_prompt}, *window]

    content = client.complete(messages)
    assert isinstance(content, str)

    # Post-processing: retry on truncation or multi-question stacking
    retry_reason = _check_output_quality(content, client.last_finish_reason)
    if retry_reason:
        logger.info("Interviewer output rejected (%s), retrying", retry_reason[0])
        retry_messages = [
            *messages,
            {"role": "assistant", "content": content},
            {"role": "user", "content": retry_reason[1]},
        ]
        retried = client.complete(retry_messages)
        assert isinstance(retried, str)
        content = retried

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
