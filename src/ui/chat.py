"""Chat interface with custom HTML message rendering and timer bar."""

from __future__ import annotations

import time

import streamlit as st

from src.models.state import StageEnum

# Timer thresholds per stage: (warning_sec, danger_sec, critical_sec)
TIMER_THRESHOLDS = {
    StageEnum.STAGE_A: (60, 120, 180),
    StageEnum.STAGE_B: (45, 90, 150),
    StageEnum.STAGE_C: (30, 60, 120),
}


def _stage_css_class(stage: str | StageEnum) -> str:
    """Map stage to CSS class for color escalation."""
    if isinstance(stage, StageEnum):
        stage = stage.value
    mapping = {"stage_a": "stage-a", "stage_b": "stage-b", "stage_c": "stage-c"}
    return mapping.get(stage, "stage-a")


def _render_message_html(role: str, content: str, stage: str = "", is_follow_up: bool = False) -> str:
    """Generate HTML for a single message bubble."""
    import html as html_mod

    escaped = html_mod.escape(content).replace("\n", "<br>")

    if role == "interviewer":
        stage_cls = _stage_css_class(stage)
        follow_cls = " follow-up" if is_follow_up else ""
        return f"""<div class="msg-interviewer {stage_cls}{follow_cls}">
            <div class="msg-label">面试官</div>
            <div>{escaped}</div>
        </div>"""
    elif role == "candidate":
        return f"""<div class="msg-candidate">
            <div class="msg-label">你</div>
            <div>{escaped}</div>
        </div>"""
    elif role == "transition":
        # Transition markers are rendered by transition.py, skip here
        return ""
    else:
        return f"""<div class="msg-system">{escaped}</div>"""


def render_chat(current_stage: StageEnum | None = None) -> None:
    """Render the main chat area with custom HTML message bubbles."""
    messages = st.session_state.get("display_messages", [])

    for msg in messages:
        role = msg.get("role", "system")
        content = msg.get("content", "")
        stage = msg.get("stage", "")
        is_follow_up = msg.get("is_follow_up", False)

        if role == "transition":
            # Transition cards rendered inline by app.py
            continue

        html = _render_message_html(role, content, stage, is_follow_up)
        if html:
            st.markdown(html, unsafe_allow_html=True)


def render_timer_bar(current_stage: StageEnum | None = None) -> None:
    """Render the response timer bar above the input area."""
    last_q_time = st.session_state.get("last_question_time")
    if not last_q_time:
        return

    elapsed = time.time() - last_q_time
    stage = current_stage or StageEnum.STAGE_A
    warning, danger, critical = TIMER_THRESHOLDS.get(stage, (60, 120, 180))

    if elapsed >= critical:
        bar_class = "timer-bar--critical"
        timer_text = "面试官似乎在记录什么..."
    elif elapsed >= danger:
        bar_class = "timer-bar--danger"
        timer_text = "面试官似乎在记录什么..."
    elif elapsed >= warning:
        bar_class = "timer-bar--warning"
        timer_text = "面试官在等待你的回答..."
    else:
        bar_class = "timer-bar--normal"
        timer_text = ""

    st.markdown(f'<div class="timer-bar {bar_class}"></div>', unsafe_allow_html=True)
    if timer_text:
        st.markdown(f'<div class="timer-text">{timer_text}</div>', unsafe_allow_html=True)


def render_thinking_indicator(current_stage: StageEnum | None = None) -> str:
    """Return HTML for the interviewer thinking indicator."""
    stage_cls = _stage_css_class(current_stage) if current_stage else "stage-a"
    return f'<div class="thinking-indicator {stage_cls}">...</div>'


def render_input() -> tuple[str | None, bool]:
    """Render the chat input. Returns (user_input, help_clicked).

    Note: the help button is now in Coach Zone, so this only handles chat_input.
    """
    user_input = st.chat_input("输入你的回答...", key="chat_input")
    if user_input:
        return user_input, False
    return None, False
