"""Coach Zone — always-visible helper panel with privacy reinforcement."""

from __future__ import annotations

import streamlit as st

from src.models.state import StageEnum

STAGE_HINTS = {
    StageEnum.STAGE_A: "面试官在验证你的项目经验。别慌，把细节说清楚就好。",
    StageEnum.STAGE_B: "面试官在测试你的实战能力。关键是展示结构化的思考过程。",
    StageEnum.STAGE_C: "最后冲刺。面试官想看到你的自我认知和成长思维。",
}


def render_coach_zone(
    help_response: dict | None,
    current_stage: StageEnum | None = None,
    help_fresh: bool = False,
) -> bool:
    """Render the always-visible Coach Zone. Returns True if help button clicked."""
    fresh_cls = "coach-zone--fresh" if help_fresh else ""
    st.markdown(f'<div class="coach-zone {fresh_cls}">', unsafe_allow_html=True)

    # Header
    st.markdown(
        '<div class="coach-header">&#128274; 私密教练通道</div>',
        unsafe_allow_html=True,
    )

    if help_response:
        _render_help_response(help_response)
    else:
        _render_standby(current_stage)

    # Privacy footer (always visible)
    st.markdown(
        '<div class="coach-privacy-footer">&#128274; 面试官无法看到此内容</div>',
        unsafe_allow_html=True,
    )

    st.markdown("</div>", unsafe_allow_html=True)

    # Help button — inside the coach zone
    help_clicked = st.button(
        "&#128161; 教练分析",
        key="coach_help_btn",
        use_container_width=True,
    )

    return help_clicked


def _render_standby(current_stage: StageEnum | None) -> None:
    """Render the standby state with stage-aware coaching hint."""
    st.markdown(
        '<div class="coach-standby">&#128737; 你的专属教练随时待命</div>',
        unsafe_allow_html=True,
    )

    stage = current_stage or StageEnum.STAGE_A
    hint = STAGE_HINTS.get(stage, STAGE_HINTS[StageEnum.STAGE_A])
    st.markdown(
        f'<div class="coach-stage-hint">{hint}</div>',
        unsafe_allow_html=True,
    )


def _render_help_response(help_response: dict) -> None:
    """Render the structured help response with tabs."""
    tab_answer, tab_analysis, tab_keypoints = st.tabs(
        ["完美回答", "破题心法", "要点速览"]
    )

    with tab_answer:
        answer = help_response.get("perfect_answer", "")
        st.markdown(
            f'<div class="coach-answer-block">{answer}</div>',
            unsafe_allow_html=True,
        )

    with tab_analysis:
        analysis = help_response.get("analysis", "")
        st.markdown(analysis)

    with tab_keypoints:
        key_points = help_response.get("key_points", [])
        for point in key_points:
            st.markdown(
                f'<div class="coach-keypoint">&#x2022; {point}</div>',
                unsafe_allow_html=True,
            )
