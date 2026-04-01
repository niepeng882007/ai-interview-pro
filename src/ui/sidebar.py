"""Sidebar with resume input, enhanced interview status, and session history."""

from __future__ import annotations

import json

import streamlit as st

from src.models.resume import ResumeSchema
from src.models.state import StageEnum

STAGE_LABELS = {
    StageEnum.STAGE_A: "A - 深挖验证",
    StageEnum.STAGE_B: "B - 场景考察",
    StageEnum.STAGE_C: "C - 难点与反思",
    StageEnum.FINISHED: "已完成",
}

SAMPLE_RESUME = """{
  "name": "张三",
  "target_role": "高级后端工程师",
  "years_of_experience": 5,
  "skills": [
    {"name": "Java", "proficiency": "expert"},
    {"name": "Redis", "proficiency": "proficient"}
  ],
  "work_experience": [
    {
      "company": "某互联网公司",
      "title": "后端工程师",
      "duration": "2021-至今",
      "projects": [
        {
          "name": "分布式缓存平台",
          "role": "核心开发",
          "duration": "2022-2023",
          "tech_stack": ["Java", "Redis", "Kafka"],
          "description": "负责公司统一缓存平台设计与开发",
          "highlights": ["设计多级缓存架构"],
          "challenges": ["大规模集群一致性"]
        }
      ]
    }
  ],
  "education": "某985大学 计算机硕士"
}"""


def render_sidebar() -> dict | None:
    """Render sidebar with resume input and interview status. Returns parsed resume or None."""
    with st.sidebar:
        st.title("AI 面试官")
        st.markdown("---")

        # Resume input
        st.subheader("简历输入")
        resume_json = st.text_area(
            "粘贴 JSON 格式简历",
            value=SAMPLE_RESUME if "resume_text" not in st.session_state else st.session_state.resume_text,
            height=300,
            key="resume_input",
        )
        st.session_state.resume_text = resume_json

        if st.button("验证简历", use_container_width=True):
            try:
                data = json.loads(resume_json)
                ResumeSchema.model_validate(data)
                st.session_state.resume_valid = True
                st.session_state.resume_data = data
                st.success(f"简历验证通过：{data['name']} - {data['target_role']}")
            except json.JSONDecodeError:
                st.error("JSON 格式错误，请检查输入")
                st.session_state.resume_valid = False
            except Exception as e:
                st.error(f"简历格式不符合要求：{e}")
                st.session_state.resume_valid = False

        st.markdown("---")

        # Interview status (enhanced)
        if st.session_state.get("interview_active"):
            state = st.session_state.get("interview_state", {})
            _render_interview_status(state)

        # Session history
        if st.session_state.get("resume_valid"):
            _render_session_history()

    return st.session_state.get("resume_data") if st.session_state.get("resume_valid") else None


def _render_interview_status(state: dict) -> None:
    """Render enhanced interview status with progress bar and topic tags."""
    st.subheader("面试状态")

    current_stage = state.get("current_stage", StageEnum.STAGE_A)
    stage_label = STAGE_LABELS.get(current_stage, str(current_stage))
    st.metric("当前阶段", stage_label)

    # Turn progress bar (bounded 0-10)
    stage_turn_count = state.get("stage_turn_count", 0)
    turn_count = state.get("turn_count", 0)

    progress_value = min(stage_turn_count / 10, 1.0)
    st.progress(progress_value)
    st.caption(f"第 {stage_turn_count} 轮 / 最少 3 轮，最多 10 轮　|　总轮次：{turn_count}")

    # Transition readiness notices
    if stage_turn_count >= 8:
        st.warning("阶段即将结束", icon="⏰")
    elif stage_turn_count >= 3:
        st.markdown(
            '<div class="sidebar-transition-notice">已达到最低轮次，面试官可能随时推进到下一阶段</div>',
            unsafe_allow_html=True,
        )

    # Entry project & focus area
    entry = state.get("entry_project", "")
    focus = state.get("focus_area", "")
    if entry:
        st.info(f"切入项目：{entry}\n焦点：{focus}")

    # Topics explored (tags)
    topics_covered = state.get("topics_covered", {})
    stage_key = current_stage.value if isinstance(current_stage, StageEnum) else current_stage
    stage_topics = topics_covered.get(stage_key, {})
    if stage_topics:
        st.markdown("**已探索话题**")
        tags_html = "".join(
            f'<span class="topic-tag">{topic}</span>'
            for topic in stage_topics
        )
        st.markdown(tags_html, unsafe_allow_html=True)

    # Completed stage scores
    summaries = state.get("stage_summaries", [])
    if summaries:
        st.markdown("---")
        st.markdown("**已完成阶段**")
        for summary in summaries:
            stage_val = summary.get("stage", "")
            if isinstance(stage_val, StageEnum):
                label = STAGE_LABELS.get(stage_val, str(stage_val))
            else:
                label = STAGE_LABELS.get(StageEnum(stage_val), stage_val) if stage_val else "未知"
            topic_count = len(summary.get("topics_assessed", []))
            findings = summary.get("key_findings", [])
            with st.expander(f"{label}（{topic_count} 个话题）"):
                for f in findings:
                    st.markdown(f"- {f}")

    st.markdown("---")
    if st.button("结束面试", type="secondary", use_container_width=True):
        st.session_state.interview_active = False
        st.session_state.show_final = True
        st.rerun()


def _render_session_history() -> None:
    """Render past interview session history."""
    repo = st.session_state.get("repo")
    resume_name = st.session_state.get("resume_data", {}).get("name", "")
    if not repo or not resume_name:
        return

    history = repo.get_session_history(resume_name)
    if history:
        st.markdown("---")
        st.subheader("历史面试")
        for sess in history[:5]:
            score = sess.get("final_score")
            rating = f" ({score['overall_rating']}/10)" if score else ""
            st.text(f"{sess['started_at'][:10]}{rating}")
