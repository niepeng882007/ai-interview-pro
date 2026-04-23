"""FastAPI backend — replaces Streamlit app.py as the primary server."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv()

from src.db.repository import SessionRepository
from src.graph.builder import initialize_interview, run_help_request, run_interview_turn
from src.llm.client import StructuredOutputError
from src.llm.config import MODEL_REGISTRY
from src.models.resume import ResumeSchema
from src.models.state import StageEnum

logger = logging.getLogger(__name__)

app = FastAPI(title="AI Interview Pro API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# In-memory session store (production: use Redis)
# ---------------------------------------------------------------------------
_sessions: dict[str, dict] = {}
_repo = SessionRepository()


# ---------------------------------------------------------------------------
# snake_case → camelCase conversion
# ---------------------------------------------------------------------------
def _to_camel(name: str) -> str:
    parts = name.split("_")
    return parts[0] + "".join(w.capitalize() for w in parts[1:])


def _camelise(obj: Any) -> Any:  # noqa: ANN401
    """Recursively convert dict keys from snake_case to camelCase."""
    if isinstance(obj, dict):
        return {_to_camel(k): _camelise(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_camelise(item) for item in obj]
    if isinstance(obj, StageEnum):
        return obj.value
    if hasattr(obj, "model_dump"):
        return _camelise(obj.model_dump())
    return obj


# ---------------------------------------------------------------------------
# Normalise a message (Pydantic model OR dict) → plain dict
# ---------------------------------------------------------------------------
def _norm_msg(msg: Any) -> dict:  # noqa: ANN401
    if hasattr(msg, "model_dump"):
        d = msg.model_dump()
    elif isinstance(msg, dict):
        d = dict(msg)
    else:
        d = {"role": "system", "content": str(msg), "stage": "", "turn_number": 0}

    stage = d.get("stage", "")
    if isinstance(stage, StageEnum):
        d["stage"] = stage.value
    elif hasattr(stage, "value"):
        d["stage"] = stage.value
    return d


# ---------------------------------------------------------------------------
# Build the JSON response payload from internal state
# ---------------------------------------------------------------------------
def _build_response(
    session_id: str,
    state: dict,
    *,
    pending_transition: dict | None = None,
) -> dict:
    messages = [_norm_msg(m) for m in state.get("messages", [])]

    current_stage = state.get("current_stage", StageEnum.STAGE_A)
    if isinstance(current_stage, StageEnum):
        current_stage = current_stage.value

    focus_area = state.get("focus_area", "")
    if hasattr(focus_area, "value"):
        focus_area = focus_area.value

    # Camelise nested dicts
    help_resp = state.get("last_help_response")
    if help_resp and hasattr(help_resp, "model_dump"):
        help_resp = help_resp.model_dump()

    return {
        "sessionId": session_id,
        "messages": [_camelise(m) for m in messages],
        "currentStage": current_stage,
        "turnCount": state.get("turn_count", 0),
        "stageTurnCount": state.get("stage_turn_count", 0),
        "entryProject": state.get("entry_project", ""),
        "focusArea": focus_area,
        "topicsCovered": state.get("topics_covered", {}),
        "stageSummaries": _camelise(state.get("stage_summaries", [])),
        "helpResponse": _camelise(help_resp) if help_resp else None,
        "finalEvaluation": _camelise(state.get("final_evaluation")) if state.get("final_evaluation") else None,
        "pendingTransition": _camelise(pending_transition) if pending_transition else None,
        "interviewFinished": bool(state.get("interview_finished")),
        "lastOrchestratorEval": _camelise(state.get("last_orchestrator_eval")) if state.get("last_orchestrator_eval") else None,
        "jdTitle": state.get("jd_title", ""),
        "projectTheme": state.get("project_theme", False),
        "interviewerModel": state.get("interviewer_model") or None,
        "helperModel": state.get("helper_model") or None,
    }


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------
class ValidateResumeReq(BaseModel):
    resume: dict


class StartInterviewReq(BaseModel):
    resume: dict
    jd: str | None = None
    selected_project: str | None = None
    interviewer_model: str | None = None
    helper_model: str | None = None


class TurnReq(BaseModel):
    message: str


class TranslateReq(BaseModel):
    text: str
    target_lang: str = "en"


class RenameSessionReq(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=200)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/models")
def get_available_models() -> dict:
    """Return models whose API keys are configured."""
    import os as _os
    available = [
        name for name, route in MODEL_REGISTRY.items()
        if not route.api_key_env or _os.environ.get(route.api_key_env)
    ]
    return {"models": available}


@app.post("/api/resume/validate")
async def validate_resume(body: ValidateResumeReq) -> dict:
    try:
        schema = ResumeSchema.model_validate(body.resume)
        projects = [p.name for exp in schema.work_experience for p in exp.projects]
        return {
            "valid": True,
            "name": schema.name,
            "targetRole": schema.target_role,
            "projects": projects,
        }
    except Exception as e:
        return {"valid": False, "error": str(e)}


@app.post("/api/interviews")
def start_interview(body: StartInterviewReq) -> dict:
    resume = body.resume
    try:
        ResumeSchema.model_validate(resume)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    session_id = str(uuid.uuid4())[:8]
    examined_topics = _repo.get_all_examined_topics(resume.get("name", ""))
    _repo.create_session(session_id, resume.get("name", ""), resume.get("target_role", ""))

    state = initialize_interview(
        resume, examined_topics,
        jd=body.jd,
        selected_project=body.selected_project,
        interviewer_model=body.interviewer_model or "",
        helper_model=body.helper_model or "",
    )

    # Persist first interviewer message
    _save_new_messages(state, session_id, start_idx=0)

    _sessions[session_id] = state
    return _build_response(session_id, state)


@app.post("/api/interviews/{session_id}/turn")
def interview_turn(session_id: str, body: TurnReq) -> dict:
    state = _sessions.get(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session not found")

    msg_count_before = len(state.get("messages", []))
    stage_before = state.get("current_stage")

    try:
        state = run_interview_turn(state, body.message)
    except StructuredOutputError as e:
        raise HTTPException(status_code=502, detail=f"Interview generation failed: {e}") from e

    _save_new_messages(state, session_id, start_idx=msg_count_before)

    # Detect stage transition
    stage_after = state.get("current_stage")
    stage_eval = state.get("stage_evaluation")
    pending_transition = None

    if stage_eval and stage_before != stage_after:
        # Find matching summary
        summaries = state.get("stage_summaries", [])
        matching_summary = None
        stage_before_val = stage_before.value if isinstance(stage_before, StageEnum) else stage_before
        for s in summaries:
            s_stage = s.get("stage", "")
            if isinstance(s_stage, StageEnum):
                s_stage = s_stage.value
            if s_stage == stage_before_val:
                matching_summary = s
                break

        pending_transition = {
            "completed_stage": stage_before_val,
            "next_stage": stage_after.value if isinstance(stage_after, StageEnum) else stage_after,
            "evaluation": stage_eval,
            "summary": matching_summary or {},
            "orchestrator_eval": state.get("last_orchestrator_eval"),
        }

    # Persist evaluation
    if stage_eval:
        _repo.save_stage_evaluation(session_id, stage_eval)
        topics = stage_eval.get("topics_examined", [])
        if topics:
            _repo.save_examined_topics(session_id, topics, stage_eval.get("stage", ""))
        state["stage_evaluation"] = None

    # Persist final
    if state.get("interview_finished") and state.get("final_evaluation"):
        _repo.finish_session(session_id, state["final_evaluation"])

    _sessions[session_id] = state
    return _build_response(session_id, state, pending_transition=pending_transition)


@app.post("/api/interviews/{session_id}/help")
def request_help(session_id: str) -> dict:
    state = _sessions.get(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        state = run_help_request(state)
    except StructuredOutputError as e:
        raise HTTPException(status_code=502, detail=f"Help generation failed: {e}") from e
    _sessions[session_id] = state
    return _build_response(session_id, state)


@app.post("/api/translate")
def translate_message(body: TranslateReq) -> dict:
    from src.llm.client import LLMClient

    client = LLMClient(agent_name="translator")
    instruction = (
        "Translate the following Chinese text to English. Output ONLY the translation, nothing else."
        if body.target_lang == "en"
        else "Translate the following English text to Chinese. Output ONLY the translation, nothing else."
    )
    try:
        result = client.complete([
            {"role": "system", "content": instruction},
            {"role": "user", "content": body.text},
        ])
        assert isinstance(result, str)
        return {"translatedText": result.strip()}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Translation failed: {e}")


@app.get("/api/sessions/{resume_name}/history")
async def get_history(resume_name: str) -> list[dict]:
    history = _repo.get_session_history(resume_name)
    return _camelise(history)


@app.patch("/api/sessions/{session_id}")
async def rename_session(session_id: str, body: RenameSessionReq) -> dict:
    if not _repo.rename_session(session_id, body.display_name):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"ok": True}


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str) -> dict:
    if not _repo.delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    _sessions.pop(session_id, None)
    return {"ok": True}


@app.get("/api/sessions/{session_id}/replay")
async def get_session_replay(session_id: str) -> dict:
    data = _repo.get_session_replay(session_id)
    if not data:
        raise HTTPException(status_code=404, detail="Session not found")
    return _camelise(data)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------
def _save_new_messages(state: dict, session_id: str, start_idx: int) -> None:
    for msg in state.get("messages", [])[start_idx:]:
        d = _norm_msg(msg)
        _repo.save_message(session_id, d)


# ---------------------------------------------------------------------------
# Serve built frontend (production)
# ---------------------------------------------------------------------------
import os

_dist = os.path.join(os.path.dirname(__file__), "frontend", "dist")
if os.path.isdir(_dist):
    app.mount("/", StaticFiles(directory=_dist, html=True), name="frontend")
