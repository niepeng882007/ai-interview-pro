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
    QuestionMeta,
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

    # Collect projects sorted by richness (highlights + challenges count)
    project_scores: list[tuple[str, int]] = []
    for exp in schema.work_experience:
        for proj in exp.projects:
            score = len(proj.highlights) + len(proj.challenges) + len(proj.tech_stack)
            project_scores.append((proj.name, score))

    if project_scores:
        project_scores.sort(key=lambda x: x[1], reverse=True)
        # Pick from top 2 richest projects for slight variety
        top_n = min(2, len(project_scores))
        entry_project = random.choice([p[0] for p in project_scores[:top_n]])
    else:
        entry_project = "未知项目"

    # Bias focus_area by experience level
    yoe = schema.years_of_experience
    if yoe >= 7:
        weights = {FocusArea.ARCHITECTURE: 0.6, FocusArea.ENGINEERING: 0.3, FocusArea.SOURCE_CODE: 0.1}
    elif yoe >= 3:
        weights = {FocusArea.ARCHITECTURE: 0.2, FocusArea.ENGINEERING: 0.5, FocusArea.SOURCE_CODE: 0.3}
    else:
        weights = {FocusArea.ARCHITECTURE: 0.1, FocusArea.ENGINEERING: 0.3, FocusArea.SOURCE_CODE: 0.6}
    areas, probs = zip(*weights.items())
    focus_area = random.choices(areas, weights=probs, k=1)[0]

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

    # Attach default L0 meta to the first question
    if state["messages"]:
        first_msg = state["messages"][-1]
        if hasattr(first_msg, "question_meta"):
            first_msg.question_meta = QuestionMeta(
                probing_level=0,
                intent="切入项目，了解候选人角色定位",
            )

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

    # Attach pipeline metadata to the new interviewer message
    orch_eval = state.get("last_orchestrator_eval") or {}
    stage_key = current_stage.value if hasattr(current_stage, "value") else current_stage
    stage_topics = state.get("topics_covered", {}).get(stage_key, {})
    current_topic = list(stage_topics.keys())[-1] if stage_topics else ""

    last_msg = state["messages"][-1]
    if hasattr(last_msg, "question_meta"):
        last_msg.question_meta = QuestionMeta(
            probing_level=orch_eval.get("probing_level", 0),
            intent=orch_eval.get("question_intent", ""),
            topic=current_topic,
            orchestrator_scores={
                "depth_saturation": orch_eval.get("depth_saturation", 0),
                "coverage_breadth": orch_eval.get("coverage_breadth", 0),
                "diminishing_returns": orch_eval.get("diminishing_returns", 0),
            },
        )

    return state


def run_help_request(state: dict) -> dict:
    """Process a help request: run helper node only (side-channel)."""
    state["help_requested"] = True
    updates = helper_node(state)
    state = _merge(state, updates)
    return state
