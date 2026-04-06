from __future__ import annotations

import logging
import random

from pydantic import BaseModel

from src.agents.helper import helper_node
from src.agents.interviewer import interviewer_node
from src.agents.orchestrator import (
    final_summary_node,
    orchestrator_node,
    stage_transition_node,
)
from src.llm.client import LLMClient
from src.models.resume import ResumeSchema
from src.models.state import (
    FocusArea,
    InterviewMessage,
    QuestionMeta,
    StageEnum,
)

logger = logging.getLogger(__name__)


class _JDProjectSelection(BaseModel):
    """LLM output when selecting the most JD-relevant project."""
    entry_project: str
    jd_title: str
    reason: str


def _merge(state: dict, updates: dict) -> dict:
    """Merge node output into state. Lists with operator.add semantics
    (i.e. 'messages') are concatenated; everything else is overwritten."""
    for key, val in updates.items():
        if key == "messages":
            state["messages"] = state.get("messages", []) + val
        else:
            state[key] = val
    return state


def _select_project_by_richness(schema: ResumeSchema) -> str:
    """Pick entry project by richness score (highlights + challenges + tech_stack)."""
    project_scores: list[tuple[str, int]] = []
    for exp in schema.work_experience:
        for proj in exp.projects:
            score = len(proj.highlights) + len(proj.challenges) + len(proj.tech_stack)
            project_scores.append((proj.name, score))

    if project_scores:
        project_scores.sort(key=lambda x: x[1], reverse=True)
        top_n = min(3, len(project_scores))
        return random.choice([p[0] for p in project_scores[:top_n]])
    return "未知项目"


def _select_project_by_jd(resume: dict, jd: str) -> _JDProjectSelection | None:
    """Use LLM to pick the most JD-relevant project from the resume."""
    all_projects: list[str] = []
    schema = ResumeSchema.model_validate(resume)
    for exp in schema.work_experience:
        for proj in exp.projects:
            all_projects.append(proj.name)

    if not all_projects:
        return None

    project_list = "\n".join("- " + p for p in all_projects)
    prompt = (
        "你是一个面试策略分析器。根据以下 JD 和候选人的项目列表，选出与 JD 关联度最高的项目。\n\n"
        f"## JD 内容\n{jd}\n\n"
        f"## 候选人项目列表\n{project_list}\n\n"
        "请从技能匹配、领域匹配、职责匹配三个维度综合判断，选出最相关的一个项目。\n"
        '同时从 JD 中提取职位名称。\n'
        '输出 JSON：{"entry_project": "项目名", "jd_title": "职位名", "reason": "选择理由"}'
    )

    try:
        client = LLMClient(agent_name="orchestrator")
        result = client.complete_structured(
            [
                {"role": "system", "content": prompt},
                {"role": "user", "content": "请选择最相关的项目。"},
            ],
            _JDProjectSelection,
        )
        # Validate that the selected project actually exists
        if result.entry_project not in all_projects:
            logger.warning(
                "LLM selected non-existent project %r, falling back",
                result.entry_project,
            )
            return None
        return result
    except Exception:
        logger.exception("JD-based project selection failed, falling back to richness")
        return None


def initialize_interview(
    resume: dict,
    examined_topics: list[str] | None = None,
    *,
    jd: str | None = None,
    selected_project: str | None = None,
    interviewer_model: str = "",
    helper_model: str = "",
) -> dict:
    """Create the initial interview state and run through init + first question."""
    schema = ResumeSchema.model_validate(resume)

    jd_title = ""
    project_theme = False

    # --- Entry project selection ---
    if selected_project:
        # User explicitly chose a project — validate it exists in the resume
        all_projects = [p.name for exp in schema.work_experience for p in exp.projects]
        if selected_project not in all_projects:
            raise ValueError(f"所选项目「{selected_project}」不存在于简历中")
        entry_project = selected_project
        project_theme = True
        # Still extract JD title if JD is provided
        if jd:
            selection = _select_project_by_jd(resume, jd)
            if selection:
                jd_title = selection.jd_title
    elif jd:
        selection = _select_project_by_jd(resume, jd)
        if selection:
            entry_project = selection.entry_project
            jd_title = selection.jd_title
        else:
            # Fallback to richness-based selection
            entry_project = _select_project_by_richness(schema)
    else:
        entry_project = _select_project_by_richness(schema)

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
        "jd_text": jd or "",
        "jd_title": jd_title,
        "project_theme": project_theme,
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
        "stage_evaluations": {},
        "final_evaluation": None,
        "last_orchestrator_eval": None,
        "probing_level_history": [],
        "interviewer_model": interviewer_model,
        "helper_model": helper_model,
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
