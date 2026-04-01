"""Stage Pipeline Bar — three-stage flow visualization."""

from __future__ import annotations

import streamlit as st

from src.models.state import StageEnum

PIPELINE_STAGES = [
    (StageEnum.STAGE_A, "A: 深挖验证"),
    (StageEnum.STAGE_B, "B: 场景考察"),
    (StageEnum.STAGE_C, "C: 难点与反思"),
]


def render_pipeline_bar(
    current_stage: StageEnum,
    completed_stages: list[StageEnum] | None = None,
) -> None:
    """Render the stage pipeline bar at the top of the interview zone."""
    completed = set(completed_stages or [])
    parts: list[str] = []

    for i, (stage_enum, label) in enumerate(PIPELINE_STAGES):
        if stage_enum in completed:
            parts.append(
                f'<div class="pipeline-stage pipeline-stage--completed">'
                f"&#10003; {label}</div>"
            )
        elif stage_enum == current_stage:
            parts.append(
                f'<div class="pipeline-stage pipeline-stage--active">'
                f'<span class="pipeline-dot"></span> {label}</div>'
            )
        else:
            parts.append(
                f'<div class="pipeline-stage pipeline-stage--upcoming">'
                f"&#9675; {label}</div>"
            )

        if i < len(PIPELINE_STAGES) - 1:
            parts.append('<span class="pipeline-arrow">&#10132;</span>')

    html = f'<div class="pipeline-container">{"".join(parts)}</div>'
    st.markdown(html, unsafe_allow_html=True)


def get_completed_stages(current_stage: StageEnum) -> list[StageEnum]:
    """Derive completed stages from the current stage."""
    order = [StageEnum.STAGE_A, StageEnum.STAGE_B, StageEnum.STAGE_C]
    if current_stage == StageEnum.FINISHED:
        return order
    try:
        idx = order.index(current_stage)
        return order[:idx]
    except ValueError:
        return []
