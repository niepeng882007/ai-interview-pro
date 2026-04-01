"""Final evaluation report with verdict banner and stage-by-stage breakdown."""

from __future__ import annotations

import json

import streamlit as st

from src.models.state import StageEnum

RECOMMENDATION_LABELS = {
    "STRONG_HIRE": ("强烈推荐录用", "strong-hire"),
    "HIRE": ("推荐录用", "hire"),
    "LEAN_HIRE": ("倾向录用", "lean-hire"),
    "LEAN_NO_HIRE": ("倾向不录用", "lean-no-hire"),
    "NO_HIRE": ("不推荐录用", "no-hire"),
}

STAGE_TAB_LABELS = {
    "stage_a": "A: 深挖验证",
    "stage_b": "B: 场景考察",
    "stage_c": "C: 难点与反思",
}


def render_final_report(evaluation: dict, stage_summaries: list[dict] | None = None) -> None:
    """Render the comprehensive final evaluation report."""
    st.markdown("---")
    st.header("面试评估报告")

    # Section 1: Verdict Banner
    _render_verdict_banner(evaluation)

    # Section 2: Stage-by-stage breakdown
    if stage_summaries:
        _render_stage_breakdown(evaluation, stage_summaries)

    # Section 3: Strengths and Weaknesses
    _render_strengths_weaknesses(evaluation)

    # Section 4: Detailed Feedback
    feedback = evaluation.get("detailed_feedback", "")
    if feedback:
        st.subheader("详细反馈")
        st.markdown(feedback)

    # Section 5: Next steps
    follow_up = evaluation.get("suggested_follow_up_topics", [])
    if follow_up:
        st.subheader("建议下次面试深入考察")
        tags_html = " ".join(f'<span class="topic-tag">{t}</span>' for t in follow_up)
        st.markdown(tags_html, unsafe_allow_html=True)

    # Section 6: Action buttons
    st.markdown("---")
    col_new, col_export = st.columns(2)
    with col_new:
        if st.button("开始新面试", type="primary", use_container_width=True):
            st.session_state.show_final = False
            st.session_state.interview_active = False
            st.session_state.interview_state = None
            st.rerun()
    with col_export:
        st.download_button(
            "导出报告",
            data=json.dumps(evaluation, ensure_ascii=False, indent=2),
            file_name="interview_report.json",
            mime="application/json",
            use_container_width=True,
        )


def _render_verdict_banner(evaluation: dict) -> None:
    """Render the color-coded verdict banner."""
    rating = evaluation.get("overall_rating", 0)
    recommendation = evaluation.get("recommendation", "N/A")
    label, css_class = RECOMMENDATION_LABELS.get(
        recommendation, (recommendation, "lean-hire")
    )

    st.markdown(
        f"""<div class="verdict-banner {css_class}">
            <div class="verdict-recommendation">{label}</div>
            <div class="verdict-rating">{rating}/10</div>
        </div>""",
        unsafe_allow_html=True,
    )


def _render_stage_breakdown(evaluation: dict, stage_summaries: list[dict]) -> None:
    """Render stage-by-stage scores in tabs."""
    stage_scores = evaluation.get("stage_scores", [])
    if not stage_scores and not stage_summaries:
        return

    st.subheader("分阶段详情")

    # Build tab labels from available data
    tab_labels = []
    tab_data = []
    for summary in stage_summaries:
        stage_val = summary.get("stage", "")
        if isinstance(stage_val, StageEnum):
            stage_key = stage_val.value
        else:
            stage_key = stage_val
        label = STAGE_TAB_LABELS.get(stage_key, str(stage_key))
        tab_labels.append(label)

        # Find matching score
        matching_score = None
        for score in stage_scores:
            score_stage = score.get("stage", "")
            if isinstance(score_stage, StageEnum):
                score_key = score_stage.value
            else:
                score_key = score_stage
            if score_key == stage_key:
                matching_score = score
                break
        tab_data.append((summary, matching_score))

    if not tab_labels:
        return

    tabs = st.tabs(tab_labels)
    for tab, (summary, score) in zip(tabs, tab_data):
        with tab:
            # Four-dimension scores
            if score:
                c1, c2, c3, c4 = st.columns(4)
                with c1:
                    st.metric("技术深度", f"{score.get('technical_depth', '-')}/10")
                with c2:
                    st.metric("表达清晰", f"{score.get('communication_clarity', '-')}/10")
                with c3:
                    st.metric("逻辑推理", f"{score.get('logical_reasoning', '-')}/10")
                with c4:
                    st.metric("实践经验", f"{score.get('practical_experience', '-')}/10")

                specific = score.get("specific_feedback", "")
                if specific:
                    st.info(specific)

            # Summary text
            summary_text = summary.get("summary_text", "")
            if summary_text:
                st.markdown(summary_text)

            # Key findings
            findings = summary.get("key_findings", [])
            if findings:
                st.markdown("**关键发现：**")
                for f in findings:
                    st.markdown(f"- {f}")


def _render_strengths_weaknesses(evaluation: dict) -> None:
    """Render strengths and weaknesses in two columns."""
    strengths = evaluation.get("strengths", [])
    weaknesses = evaluation.get("weaknesses", [])
    if not strengths and not weaknesses:
        return

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="strength-card">', unsafe_allow_html=True)
        st.subheader("优势")
        for s in strengths:
            st.markdown(f"- {s}")
        st.markdown("</div>", unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="weakness-card">', unsafe_allow_html=True)
        st.subheader("不足")
        for w in weaknesses:
            st.markdown(f"- {w}")
        st.markdown("</div>", unsafe_allow_html=True)
