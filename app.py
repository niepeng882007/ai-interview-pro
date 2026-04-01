from __future__ import annotations

import time
import uuid

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from src.db.repository import SessionRepository
from src.graph.builder import initialize_interview, run_help_request, run_interview_turn
from src.models.state import StageEnum
from src.ui.chat import render_chat, render_input, render_timer_bar
from src.ui.help_panel import render_coach_zone
from src.ui.progress import get_completed_stages, render_pipeline_bar
from src.ui.report import render_final_report
from src.ui.sidebar import render_sidebar
from src.ui.styles import inject_global_css
from src.ui.transition import render_transition_card

st.set_page_config(page_title="AI 面试官", layout="wide")

# Inject global CSS once
st.markdown(inject_global_css(), unsafe_allow_html=True)


def init_session_state() -> None:
    defaults = {
        "interview_active": False,
        "interview_state": None,
        "display_messages": [],
        "resume_valid": False,
        "resume_data": None,
        "resume_text": "",
        "session_id": None,
        "show_final": False,
        "repo": SessionRepository(),
        "last_question_time": None,
        "help_response_fresh": False,
        "pending_transition": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def start_interview(resume: dict) -> None:
    """Initialize and start a new interview session."""
    session_id = str(uuid.uuid4())[:8]
    repo: SessionRepository = st.session_state.repo

    examined_topics = repo.get_all_examined_topics(resume["name"])
    repo.create_session(session_id, resume["name"], resume["target_role"])

    state = initialize_interview(resume, examined_topics)

    st.session_state.interview_state = state
    st.session_state.session_id = session_id
    st.session_state.interview_active = True
    st.session_state.last_question_time = time.time()

    _save_new_messages(state, repo, session_id, start_idx=0)
    _sync_display_messages(state)


def _sync_display_messages(state: dict) -> None:
    """Sync display messages from state, adding stage metadata."""
    st.session_state.display_messages = [
        {
            "role": msg.role if hasattr(msg, "role") else msg.get("role"),
            "content": msg.content if hasattr(msg, "content") else msg.get("content", ""),
            "stage": (msg.stage.value if hasattr(msg, "stage") and hasattr(msg.stage, "value")
                      else msg.get("stage", "")),
        }
        for msg in state.get("messages", [])
    ]


def _save_new_messages(state: dict, repo: SessionRepository, session_id: str, start_idx: int) -> None:
    """Save messages from start_idx onwards to DB."""
    for msg in state.get("messages", [])[start_idx:]:
        role = msg.role if hasattr(msg, "role") else msg.get("role", "")
        content = msg.content if hasattr(msg, "content") else msg.get("content", "")
        stage = msg.stage if hasattr(msg, "stage") else msg.get("stage", "")
        turn = msg.turn_number if hasattr(msg, "turn_number") else msg.get("turn_number", 0)
        if isinstance(stage, str):
            stage_val = stage
        else:
            stage_val = stage.value if hasattr(stage, "value") else str(stage)
        repo.save_message(session_id, {
            "role": role,
            "content": content,
            "stage": stage_val,
            "turn_number": turn,
        })


def handle_user_input(user_message: str, help_requested: bool = False) -> None:
    """Process user input via manual node orchestration."""
    state = st.session_state.interview_state
    repo: SessionRepository = st.session_state.repo
    session_id = st.session_state.session_id
    msg_count_before = len(state.get("messages", []))

    if help_requested:
        state = run_help_request(state)
        st.session_state.help_response_fresh = True
    else:
        # Track stage before turn for transition detection
        stage_before = state.get("current_stage")

        state = run_interview_turn(state, user_message)

        _save_new_messages(state, repo, session_id, start_idx=msg_count_before)

        # Reset timer after interviewer responds
        st.session_state.last_question_time = time.time()
        st.session_state.help_response_fresh = False

        # Detect stage transition
        stage_after = state.get("current_stage")
        stage_eval = state.get("stage_evaluation")
        if stage_eval and stage_before != stage_after:
            # Find matching summary for the completed stage
            summaries = state.get("stage_summaries", [])
            matching_summary = None
            for s in summaries:
                s_stage = s.get("stage", "")
                if isinstance(s_stage, StageEnum):
                    s_stage = s_stage.value
                if isinstance(stage_before, StageEnum):
                    check = stage_before.value
                else:
                    check = stage_before
                if s_stage == check:
                    matching_summary = s
                    break

            st.session_state.pending_transition = {
                "completed_stage": stage_before,
                "next_stage": stage_after,
                "stage_evaluation": stage_eval,
                "stage_summary": matching_summary,
                "orchestrator_eval": state.get("last_orchestrator_eval"),
            }

    st.session_state.interview_state = state
    _sync_display_messages(state)

    # Save stage evaluation to DB and clear
    stage_eval = state.get("stage_evaluation")
    if stage_eval:
        repo.save_stage_evaluation(session_id, stage_eval)
        topics = stage_eval.get("topics_examined", [])
        if topics:
            repo.save_examined_topics(session_id, topics, stage_eval.get("stage", ""))
        state["stage_evaluation"] = None

    # Check if interview finished
    if state.get("interview_finished"):
        final = state.get("final_evaluation")
        if final:
            repo.finish_session(session_id, final)
        st.session_state.interview_active = False
        st.session_state.show_final = True


def main() -> None:
    init_session_state()
    resume = render_sidebar()

    # Final evaluation display
    if st.session_state.get("show_final"):
        state = st.session_state.interview_state
        if state:
            current_stage = state.get("current_stage", StageEnum.FINISHED)
            completed = get_completed_stages(current_stage)

            # Pipeline bar
            render_pipeline_bar(current_stage, completed)

            # Dual-column layout for final view
            interview_col, coach_col = st.columns([7, 3])
            with interview_col:
                render_chat(current_stage)
                final = state.get("final_evaluation")
                if final:
                    render_final_report(final, state.get("stage_summaries"))
            with coach_col:
                render_coach_zone(None, current_stage)
        return

    # Not in interview — show start button
    if not st.session_state.interview_active:
        st.header("AI 专属面试官")
        st.markdown("粘贴你的 JSON 格式简历到左侧，验证通过后点击开始。")

        if resume:
            if st.button("开始面试", type="primary", use_container_width=True):
                with st.spinner("正在初始化面试..."):
                    start_interview(resume)
                st.rerun()
        return

    # Active interview — dual-column layout
    state = st.session_state.interview_state
    current_stage = state.get("current_stage", StageEnum.STAGE_A)
    completed = get_completed_stages(current_stage)

    # Pipeline bar at top (full width)
    render_pipeline_bar(current_stage, completed)

    # Dual zone columns
    interview_col, coach_col = st.columns([7, 3])

    with interview_col:
        # Chat messages
        render_chat(current_stage)

        # Render pending transition card (if any)
        pending = st.session_state.get("pending_transition")
        if pending:
            render_transition_card(
                completed_stage=pending["completed_stage"],
                next_stage=pending["next_stage"],
                stage_evaluation=pending.get("stage_evaluation"),
                stage_summary=pending.get("stage_summary"),
                orchestrator_eval=pending.get("orchestrator_eval"),
            )
            st.session_state.pending_transition = None

        # Timer bar
        render_timer_bar(current_stage)

        # Chat input (must be in the column)
        user_input, _ = render_input()

    with coach_col:
        # Coach zone (always visible)
        help_response = state.get("last_help_response")
        help_fresh = st.session_state.get("help_response_fresh", False)
        help_clicked = render_coach_zone(help_response, current_stage, help_fresh)

    # Handle interactions
    if help_clicked:
        with st.spinner("教练正在分析..."):
            handle_user_input("", help_requested=True)
        st.rerun()
    elif user_input:
        with st.spinner("面试官正在思考..."):
            handle_user_input(user_input)
        st.rerun()


if __name__ == "__main__":
    main()
