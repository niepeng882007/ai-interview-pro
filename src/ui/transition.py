"""Stage transition card — renders between stages with evaluation summary."""

from __future__ import annotations

import streamlit as st

from src.models.state import StageEnum

STAGE_LABELS = {
    StageEnum.STAGE_A: "Stage A: 深挖验证",
    StageEnum.STAGE_B: "Stage B: 场景考察",
    StageEnum.STAGE_C: "Stage C: 难点与反思",
}

NEXT_STAGE_LABELS = {
    StageEnum.STAGE_B: "Stage B: 场景考察",
    StageEnum.STAGE_C: "Stage C: 难点与反思",
    StageEnum.FINISHED: "面试结束",
}


def render_transition_card(
    completed_stage: StageEnum,
    next_stage: StageEnum,
    stage_evaluation: dict | None = None,
    stage_summary: dict | None = None,
    orchestrator_eval: dict | None = None,
) -> None:
    """Render a stage transition card with scores and key findings."""
    completed_label = STAGE_LABELS.get(completed_stage, str(completed_stage))
    next_label = NEXT_STAGE_LABELS.get(next_stage, str(next_stage))

    # Divider line
    st.markdown(
        f'<div class="transition-divider">── {completed_label} 完成 ✓ ──</div>',
        unsafe_allow_html=True,
    )

    # Main card
    with st.container(border=True):
        st.markdown(f"#### {completed_label} — 评估结果")

        # Four-dimension scores
        if stage_evaluation:
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("技术深度", f"{stage_evaluation.get('technical_depth', '-')}/10")
            with c2:
                st.metric("表达清晰度", f"{stage_evaluation.get('communication_clarity', '-')}/10")
            with c3:
                st.metric("逻辑推理", f"{stage_evaluation.get('logical_reasoning', '-')}/10")
            with c4:
                st.metric("实践经验", f"{stage_evaluation.get('practical_experience', '-')}/10")

            # Specific feedback
            feedback = stage_evaluation.get("specific_feedback", "")
            if feedback:
                st.markdown(feedback)

        # Key findings from summary
        if stage_summary:
            key_findings = stage_summary.get("key_findings", [])
            if key_findings:
                st.markdown("**关键发现：**")
                for finding in key_findings:
                    st.markdown(f"- {finding}")

            # Topics examined
            topics = stage_summary.get("topics_assessed", [])
            if topics:
                tags_html = " ".join(
                    f'<span class="topic-tag">{t}</span>' for t in topics
                )
                st.markdown(tags_html, unsafe_allow_html=True)

        # Orchestrator eval details (expandable)
        if orchestrator_eval:
            with st.expander("查看调度系统分析"):
                oc1, oc2, oc3 = st.columns(3)
                with oc1:
                    st.metric("深度饱和", f"{orchestrator_eval.get('depth_saturation', '-')}")
                with oc2:
                    st.metric("覆盖广度", f"{orchestrator_eval.get('coverage_breadth', '-')}")
                with oc3:
                    st.metric("边际递减", f"{orchestrator_eval.get('diminishing_returns', '-')}")

                reasoning = orchestrator_eval.get("reasoning", "")
                if reasoning:
                    st.caption(reasoning)

        # Next stage indicator
        if next_stage != StageEnum.FINISHED:
            st.markdown(
                f'<div class="transition-next">即将进入 {next_label}</div>',
                unsafe_allow_html=True,
            )
