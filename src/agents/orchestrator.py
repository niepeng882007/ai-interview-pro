from __future__ import annotations

import json
import logging

from litellm.exceptions import (
    APIConnectionError,
    RateLimitError,
    ServiceUnavailableError,
    Timeout,
)

from src.context.static import build_jd_context, build_resume_context
from src.context.window import get_sliding_window, get_stage_messages
from src.llm.client import LLMClient
from src.models.evaluation import OverallScore, StageEvaluation
from src.models.state import (
    STAGE_ORDER,
    InterviewState,
    StageEnum,
    StageSummary,
)
from src.prompts import loader

logger = logging.getLogger(__name__)

_ORCHESTRATOR_LLM_ERRORS = (
    APIConnectionError,
    RateLimitError,
    ServiceUnavailableError,
    Timeout,
)

STAGE_LABELS = {
    StageEnum.STAGE_A: "Stage A - 深挖验证",
    StageEnum.STAGE_B: "Stage B - 场景考察",
    StageEnum.STAGE_C: "Stage C - 难点与反思",
}


def orchestrator_node(state: InterviewState) -> dict:
    """Agent C: evaluate whether to transition to the next stage."""
    client = LLMClient(agent_name="orchestrator")
    current_stage = state["current_stage"]
    stage_turn_count = state.get("stage_turn_count", 0)
    topics_covered = state.get("topics_covered", {}).get(current_stage.value, {})

    window = get_sliding_window(state.get("messages", []))

    probing_level_history = list(state.get("probing_level_history", []))

    system_prompt = loader.render(
        "orchestrator_eval.j2",
        current_stage=current_stage.value,
        current_stage_label=STAGE_LABELS.get(current_stage, str(current_stage)),
        stage_turn_count=stage_turn_count,
        topics_covered=topics_covered,
        sliding_window=[
            {"role": m["role"], "content": m["content"]} for m in window
        ],
        window_size=len(window),
        project_theme=state.get("project_theme", False),
        entry_project=state.get("entry_project", ""),
        probing_level_history=probing_level_history[-5:],  # last 5 for context
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "请评估当前阶段是否应该流转到下一阶段。"},
    ]

    try:
        raw = client.complete(messages, json_mode=True)
        assert isinstance(raw, str)
        result = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Orchestrator returned invalid JSON, defaulting to no transition")
        result = {"should_transition": False, "new_topics_identified": []}
    except _ORCHESTRATOR_LLM_ERRORS as exc:
        logger.warning(
            "Orchestrator LLM call failed, defaulting to no transition: %s",
            exc,
        )
        result = {"should_transition": False, "new_topics_identified": []}

    should_transition = result.get("should_transition", False)

    # Enforce hard floors/ceilings (Stage B requires minimum 5 turns)
    min_turns = 5 if current_stage == StageEnum.STAGE_B else 3
    if stage_turn_count < min_turns:
        should_transition = False
    elif stage_turn_count >= 10:
        should_transition = True

    # Merge new topics (normalize to lowercase english keys)
    updated_topics = dict(state.get("topics_covered", {}))
    stage_topics = dict(updated_topics.get(current_stage.value, {}))
    for topic_str in result.get("new_topics_identified", []):
        if ":" in topic_str:
            topic, aspect = topic_str.split(":", 1)
            topic = topic.strip().lower().replace(" ", "_")
            aspect = aspect.strip().lower().replace(" ", "_")
            stage_topics.setdefault(topic, [])
            if aspect and aspect not in stage_topics[topic]:
                stage_topics[topic].append(aspect)
        else:
            normalized = topic_str.strip().lower().replace(" ", "_")
            if normalized:
                stage_topics.setdefault(normalized, [])
    updated_topics[current_stage.value] = stage_topics

    # Capture transition evaluation dimensions for UI transparency
    current_probing_level = result.get("probing_level", 0)
    orchestrator_eval = {
        "depth_saturation": result.get("depth_saturation", 0),
        "coverage_breadth": result.get("coverage_breadth", 0),
        "diminishing_returns": result.get("diminishing_returns", 0),
        "composite_score": result.get("composite_score", 0),
        "reasoning": result.get("reasoning", ""),
        "probing_level": current_probing_level,
        "question_intent": result.get("question_intent", ""),
        "consecutive_l3_turns": result.get("consecutive_l3_turns", 0),
        "we_usage_unchallenged": result.get("we_usage_unchallenged", False),
        "narrative_repetition": result.get("narrative_repetition", False),
    }

    # Append to probing level history for accurate L3 counting
    probing_level_history.append(current_probing_level)

    return {
        "should_transition": should_transition,
        "topics_covered": updated_topics,
        "last_orchestrator_eval": orchestrator_eval,
        "probing_level_history": probing_level_history,
    }


def stage_transition_node(state: InterviewState) -> dict:
    """Agent C: generate stage summary + evaluation, advance to next stage."""
    client = LLMClient(agent_name="orchestrator")
    current_stage = state["current_stage"]

    # Get messages for the completed stage
    stage_msgs = get_stage_messages(state.get("messages", []), current_stage)
    stage_conversation = [
        {
            "role": msg.role if hasattr(msg, "role") else msg.get("role"),
            "content": msg.content if hasattr(msg, "content") else msg.get("content", ""),
        }
        for msg in stage_msgs
    ]

    resume_context = build_resume_context(
        state["resume"], state["entry_project"]
    )

    # Build prior scores from existing stage evaluations for inverse-growth check
    prior_scores = {}
    for prev_summary in state.get("stage_summaries", []):
        stage_key = prev_summary.get("stage")
        if stage_key and stage_key in [s.value for s in StageEnum]:
            label = STAGE_LABELS.get(StageEnum(stage_key), stage_key)
            # Find matching evaluation from state
            prev_eval = state.get("stage_evaluations", {}).get(stage_key, {})
            if prev_eval:
                prior_scores[label] = {
                    "technical_depth": prev_eval.get("technical_depth", "N/A"),
                    "communication_clarity": prev_eval.get("communication_clarity", "N/A"),
                    "logical_reasoning": prev_eval.get("logical_reasoning", "N/A"),
                    "practical_experience": prev_eval.get("practical_experience", "N/A"),
                }

    # Generate summary
    system_prompt = loader.render(
        "orchestrator_summary.j2",
        completed_stage_label=STAGE_LABELS.get(current_stage, str(current_stage)),
        stage_conversation=stage_conversation,
        resume_context=resume_context,
        prior_scores=prior_scores,
        project_theme=state.get("project_theme", False),
        entry_project=state.get("entry_project", ""),
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "请生成该阶段的评估摘要。"},
    ]

    raw = client.complete(messages, json_mode=True, max_tokens=2048)
    assert isinstance(raw, str)

    try:
        summary_data = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Stage summary parse failed, using defaults")
        summary_data = {
            "summary_text": "阶段评估生成失败",
            "key_findings": [],
            "topics_assessed": [],
            "scoring_breakdown": {},
            "specific_feedback": "",
        }

    stage_summary = StageSummary(
        stage=current_stage,
        summary_text=summary_data.get("summary_text", ""),
        key_findings=summary_data.get("key_findings", []),
        topics_assessed=summary_data.get("topics_assessed", []),
        probing_suggestions=summary_data.get("probing_suggestions", []),
    )

    # Build StageEvaluation
    scoring = summary_data.get("scoring_breakdown", {})
    stage_eval = StageEvaluation(
        stage=current_stage,
        technical_depth=scoring.get("technical_depth", 5),
        communication_clarity=scoring.get("communication_clarity", 5),
        logical_reasoning=scoring.get("logical_reasoning", 5),
        practical_experience=scoring.get("practical_experience", 5),
        specific_feedback=summary_data.get("specific_feedback", ""),
        topics_examined=summary_data.get("topics_assessed", []),
    )

    # Advance stage
    current_idx = STAGE_ORDER.index(current_stage)
    if current_idx + 1 < len(STAGE_ORDER):
        next_stage = STAGE_ORDER[current_idx + 1]
        interview_finished = False
    else:
        next_stage = StageEnum.FINISHED
        interview_finished = True

    summaries = list(state.get("stage_summaries", []))
    summaries.append(stage_summary.model_dump())

    # Accumulate evaluations keyed by stage for cross-stage score comparison
    all_evals = dict(state.get("stage_evaluations", {}))
    all_evals[current_stage.value] = stage_eval.model_dump()

    return {
        "current_stage": next_stage,
        "stage_turn_count": 0,
        "probing_level_history": [],  # reset for new stage
        "stage_summaries": summaries,
        "stage_evaluation": stage_eval.model_dump(),
        "stage_evaluations": all_evals,
        "should_transition": False,
        "interview_finished": interview_finished,
    }


def final_summary_node(state: InterviewState) -> dict:
    """Agent C: generate final overall assessment."""
    client = LLMClient(agent_name="orchestrator")

    resume_context = build_resume_context(
        state["resume"], state["entry_project"]
    )

    jd_text = state.get("jd_text", "")
    jd_context = build_jd_context(jd_text) if jd_text else ""

    system_prompt = loader.render(
        "orchestrator_final.j2",
        stage_summaries=state.get("stage_summaries", []),
        target_role=state["resume"].get("target_role", ""),
        resume_context=resume_context,
        jd_context=jd_context,
        project_theme=state.get("project_theme", False),
        entry_project=state.get("entry_project", ""),
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "请生成最终评估报告。"},
    ]

    overall = client.complete_structured(messages, OverallScore, max_tokens=4096)
    return {"final_evaluation": overall.model_dump()}
