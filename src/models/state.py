from __future__ import annotations

import operator
from enum import Enum
from typing import Annotated

from pydantic import BaseModel
from typing_extensions import TypedDict


class StageEnum(str, Enum):
    STAGE_A = "stage_a"
    STAGE_B = "stage_b"
    STAGE_C = "stage_c"
    FINISHED = "finished"


STAGE_ORDER = [StageEnum.STAGE_A, StageEnum.STAGE_B, StageEnum.STAGE_C]


class FocusArea(str, Enum):
    ARCHITECTURE = "architecture"
    SOURCE_CODE = "source_code"
    ENGINEERING = "engineering"


class QuestionMeta(BaseModel):
    probing_level: int = 0
    intent: str = ""
    topic: str = ""
    orchestrator_scores: dict = {}


class InterviewMessage(BaseModel):
    role: str  # "interviewer" | "candidate" | "system"
    content: str
    stage: StageEnum
    turn_number: int
    question_meta: QuestionMeta | None = None


class StageSummary(BaseModel):
    stage: StageEnum
    summary_text: str
    key_findings: list[str]
    topics_assessed: list[str]
    probing_suggestions: list[str] = []


class InterviewState(TypedDict):
    # Core conversation
    messages: Annotated[list, operator.add]
    current_stage: StageEnum
    turn_count: int
    stage_turn_count: int

    # Initialization context
    resume: dict
    entry_project: str
    focus_area: FocusArea
    jd_text: str
    jd_title: str
    project_theme: bool  # True = user selected a specific project for deep-dive

    # Context & memory
    stage_summaries: list[dict]
    examined_topics: list[str]  # cross-session dedup from DB
    topics_covered: dict  # {"stage_a": {"redis": ["eviction", ...]}}

    # Control flags
    help_requested: bool
    should_transition: bool
    interview_finished: bool

    # Probing level tracking
    probing_level_history: list[int]  # per-turn probing levels for accurate L3 counting

    # Outputs
    last_interviewer_message: str
    last_help_response: dict | None
    stage_evaluation: dict | None
    stage_evaluations: dict  # {"stage_a": {...scores...}, "stage_b": {...}}
    final_evaluation: dict | None
    last_orchestrator_eval: dict | None  # transition dimension scores

    # Model overrides (display name, empty string = use agent default)
    interviewer_model: str
    helper_model: str
