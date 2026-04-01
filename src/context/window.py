from __future__ import annotations

WINDOW_SIZE = 5

ROLE_MAP = {
    "interviewer": "assistant",
    "candidate": "user",
    "system": "system",
}


def get_sliding_window(
    messages: list,
    window_size: int = WINDOW_SIZE,
) -> list[dict[str, str]]:
    """Return last N messages formatted for LLM consumption."""
    recent = messages[-window_size:] if messages else []
    return [
        {
            "role": ROLE_MAP.get(msg.role, "user") if hasattr(msg, "role") else ROLE_MAP.get(msg.get("role", ""), "user"),
            "content": msg.content if hasattr(msg, "content") else msg.get("content", ""),
        }
        for msg in recent
    ]


def get_stage_messages(messages: list, stage: str) -> list:
    """Return all messages belonging to a specific stage."""
    return [
        msg for msg in messages
        if (msg.stage if hasattr(msg, "stage") else msg.get("stage")) == stage
    ]
