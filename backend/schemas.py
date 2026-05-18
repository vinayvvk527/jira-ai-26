"""Pydantic models for the requirements-breakdown API."""

from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


# ---------- Work items ----------

class Story(BaseModel):
    id: str = Field(..., description="Stable id, e.g. STORY-1")
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    acceptance_criteria: List[str] = Field(default_factory=list)
    story_points: int = Field(
        3, ge=1, le=21,
        description="Fibonacci-ish estimate: 1, 2, 3, 5, 8, 13, 21.",
    )


class Task(BaseModel):
    id: str = Field(..., description="Stable id, e.g. TASK-1")
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    assignee_type: Literal["dev", "qa", "design", "devops"]
    parent_story_id: Optional[str] = None
    estimate_hours: float = Field(4.0, ge=0.25, le=80)


class Bug(BaseModel):
    id: str = Field(..., description="Stable id, e.g. BUG-1")
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    severity: Literal["low", "medium", "high", "critical"]
    steps_to_reproduce: List[str] = Field(default_factory=list)
    expected_behavior: str = ""
    actual_behavior: str = ""


# ---------- API contract ----------

class BreakdownRequest(BaseModel):
    project_name: str = Field("Untitled project", description="Optional label.")
    requirements: str = Field(
        ...,
        min_length=20,
        description="Free-form requirements text from the BA.",
    )
    extra_context: Optional[str] = Field(
        None,
        description="Optional extra context: tech stack, constraints, prior work.",
    )


class Breakdown(BaseModel):
    project_name: str
    summary: str = Field(
        ...,
        description="One-paragraph summary of what's being built.",
    )
    stories: List[Story] = Field(default_factory=list)
    tasks: List[Task] = Field(default_factory=list)
    bugs: List[Bug] = Field(
        default_factory=list,
        description="Edge cases / likely bugs spotted in the requirements.",
    )


class APIError(BaseModel):
    detail: str
