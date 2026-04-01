from __future__ import annotations

from pydantic import BaseModel


class HelpResponse(BaseModel):
    perfect_answer: str
    analysis: str
    key_points: list[str]
