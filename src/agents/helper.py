from __future__ import annotations

from src.context.static import build_resume_context
from src.llm.client import LLMClient
from src.models.messages import HelpResponse
from src.models.state import InterviewState, StageEnum
from src.prompts import loader

STAGE_LABELS = {
    StageEnum.STAGE_A: "Stage A - 深挖验证",
    StageEnum.STAGE_B: "Stage B - 场景考察",
    StageEnum.STAGE_C: "Stage C - 难点与反思",
}


def helper_node(state: InterviewState) -> dict:
    """Agent B: professional coach. Provides perfect answer + analysis.

    Output is side-channel only — NOT appended to messages.
    Agent A never sees this.
    """
    client = LLMClient(
        agent_name="helper",
        model_override=state.get("helper_model") or None,
    )

    resume_context = build_resume_context(
        state["resume"], state["entry_project"]
    )
    current_stage = state["current_stage"]

    # Find last candidate message (if any)
    user_response = ""
    for msg in reversed(state.get("messages", [])):
        role = msg.role if hasattr(msg, "role") else msg.get("role")
        if role == "candidate":
            user_response = msg.content if hasattr(msg, "content") else msg.get("content", "")
            break

    system_prompt = loader.render(
        "helper_system.j2",
        resume_context=resume_context,
        current_stage=current_stage.value,
        current_stage_label=STAGE_LABELS.get(current_stage, str(current_stage)),
        current_question=state.get("last_interviewer_message", ""),
        user_response=user_response,
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "请根据以上信息提供完美回答和破题心法。"},
    ]

    help_response = client.complete_structured(messages, HelpResponse)

    return {
        "last_help_response": help_response.model_dump(),
        "help_requested": False,
    }
