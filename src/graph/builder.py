from __future__ import annotations

import random

from src.agents.helper import helper_node
from src.agents.interviewer import interviewer_node
from src.agents.orchestrator import (
    final_summary_node,
    orchestrator_node,
    stage_transition_node,
)
from src.models.resume import ResumeSchema
from src.models.state import (
    FocusArea,
    InterviewMessage,
    StageEnum,
)


def _merge(state: dict, updates: dict) -> dict:
    """Merge node output into state. Lists with operator.add semantics
    (i.e. 'messages') are concatenated; everything else is overwritten."""
    for key, val in updates.items():
        if key == "messages":
            state["messages"] = state.get("messages", []) + val
        else:
            state[key] = val
    return state


def initialize_interview(resume: dict, examined_topics: list[str] | None = None) -> dict:
    """Create the initial interview state and run through init + first question."""
    schema = ResumeSchema.model_validate(resume)

    projects: list[str] = []
    for exp in schema.work_experience:
        for proj in exp.projects:
            projects.append(proj.name)

    entry_project = random.choice(projects) if projects else "未知项目"
    focus_area = random.choice(list(FocusArea))

    state: dict = {
        "messages": [],
        "resume": resume,
        "entry_project": entry_project,
        "focus_area": focus_area,
        "current_stage": StageEnum.STAGE_A,
        "turn_count": 0,
        "stage_turn_count": 0,
        "stage_summaries": [],
        "examined_topics": examined_topics or [],
        "topics_covered": {},
        "help_requested": False,
        "should_transition": False,
        "interview_finished": False,
        "last_interviewer_message": "",
        "last_help_response": None,
        "stage_evaluation": None,
        "final_evaluation": None,
        "last_orchestrator_eval": None,
    }

    # Generate first interviewer question
    updates = interviewer_node(state)
    state = _merge(state, updates)
    return state


def run_interview_turn(state: dict, candidate_message: str) -> dict:
    """Process one candidate turn: candidate → orchestrator → [transition] → interviewer.

    Manual node orchestration — no graph.invoke() to avoid re-init / infinite loop.
    """
    current_stage = state.get("current_stage", StageEnum.STAGE_A)
    turn_count = state.get("turn_count", 0) + 1

    # 1. Inject candidate message
    new_msg = InterviewMessage(
        role="candidate",
        content=candidate_message,
        stage=current_stage,
        turn_number=turn_count,
    )
    state["messages"] = state.get("messages", []) + [new_msg]
    state["turn_count"] = turn_count
    state["stage_turn_count"] = state.get("stage_turn_count", 0) + 1
    state["last_help_response"] = None  # clear previous help

    # 2. Orchestrator evaluates progress
    updates = orchestrator_node(state)
    state = _merge(state, updates)

    # 3. If transition needed, run stage_transition
    if state.get("should_transition"):
        updates = stage_transition_node(state)
        state = _merge(state, updates)

    # 4. If interview finished, generate final summary
    if state.get("interview_finished"):
        updates = final_summary_node(state)
        state = _merge(state, updates)
        return state

    # 5. Generate next interviewer question
    updates = interviewer_node(state)
    state = _merge(state, updates)
    return state


def run_help_request(state: dict) -> dict:
    """Process a help request: run helper node only (side-channel)."""
    state["help_requested"] = True
    updates = helper_node(state)
    state = _merge(state, updates)
    return state
