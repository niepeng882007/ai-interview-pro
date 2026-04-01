from __future__ import annotations

from pydantic import BaseModel, Field


class TechSkill(BaseModel):
    name: str
    proficiency: str = Field(description="expert | proficient | familiar")


class Project(BaseModel):
    name: str
    role: str
    duration: str
    tech_stack: list[str]
    description: str
    highlights: list[str] = Field(default_factory=list)
    challenges: list[str] = Field(default_factory=list)


class WorkExperience(BaseModel):
    company: str
    title: str
    duration: str
    projects: list[Project]


class ResumeSchema(BaseModel):
    name: str
    target_role: str
    years_of_experience: int
    skills: list[TechSkill]
    work_experience: list[WorkExperience]
    education: str = ""
