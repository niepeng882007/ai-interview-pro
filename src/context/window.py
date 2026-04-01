from __future__ import annotations

WINDOW_SIZE = 5
STAGE_WINDOW_SIZE = 10
CROSS_STAGE_TAIL = 2

ROLE_MAP = {
    "interviewer": "assistant",
    "candidate": "user",
    "system": "system",
}


def _format_msg(msg) -> dict[str, str]:
    """Convert a message (Pydantic model or dict) to LLM-compatible dict."""
    role = msg.role if hasattr(msg, "role") else msg.get("role", "")
    content = msg.content if hasattr(msg, "content") else msg.get("content", "")
    return {"role": ROLE_MAP.get(role, "user"), "content": content}


def _get_stage(msg) -> str:
    """Extract stage value from a message."""
    return msg.stage if hasattr(msg, "stage") else msg.get("stage", "")


def get_sliding_window(
    messages: list,
    window_size: int = WINDOW_SIZE,
) -> list[dict[str, str]]:
    """Return last N messages formatted for LLM consumption."""
    recent = messages[-window_size:] if messages else []
    return [_format_msg(msg) for msg in recent]


def get_stage_aware_window(
    messages: list,
    current_stage,
    *,
    stage_limit: int = STAGE_WINDOW_SIZE,
    cross_stage_tail: int = CROSS_STAGE_TAIL,
) -> list[dict[str, str]]:
    """Return messages with stage awareness: all current-stage messages (capped)
    plus a short tail from the previous stage for continuity."""
    if not messages:
        return []

    stage_val = current_stage.value if hasattr(current_stage, "value") else str(current_stage)
    stage_msgs = [m for m in messages if _get_stage(m) == stage_val]
    prior_msgs = [m for m in messages if _get_stage(m) != stage_val]

    tail = prior_msgs[-cross_stage_tail:] if prior_msgs else []
    current = stage_msgs[-stage_limit:]

    return [_format_msg(m) for m in tail + current]


def get_stage_messages(messages: list, stage) -> list:
    """Return all messages belonging to a specific stage."""
    stage_val = stage.value if hasattr(stage, "value") else str(stage)
    return [msg for msg in messages if _get_stage(msg) == stage_val]
