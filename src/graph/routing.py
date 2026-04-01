from __future__ import annotations

from src.models.state import InterviewState


def route_after_candidate(state: InterviewState) -> str:
    if state["help_requested"]:
        return "helper"
    return "orchestrator"


def route_after_orchestrator(state: InterviewState) -> str:
    if state["should_transition"]:
        return "stage_transition"
    return "interviewer"


def route_after_transition(state: InterviewState) -> str:
    if state["interview_finished"]:
        return "final_summary"
    return "interviewer"
