from __future__ import annotations

from pydantic import BaseModel, Field

from src.models.state import StageEnum


class StageEvaluation(BaseModel):
    stage: StageEnum
    technical_depth: int = Field(ge=1, le=10)
    communication_clarity: int = Field(ge=1, le=10)
    logical_reasoning: int = Field(ge=1, le=10)
    practical_experience: int = Field(ge=1, le=10)
    specific_feedback: str
    topics_examined: list[str]


class OverallScore(BaseModel):
    stage_scores: list[StageEvaluation] = Field(default_factory=list)
    overall_rating: float = Field(ge=0, le=10)
    strengths: list[str]
    weaknesses: list[str]
    recommendation: str  # STRONG_HIRE | HIRE | LEAN_HIRE | LEAN_NO_HIRE | NO_HIRE
    detailed_feedback: str
    suggested_follow_up_topics: list[str]
    jd_match_analysis: str = ""
