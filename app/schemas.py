from __future__ import annotations

import math
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SkillVector(BaseModel):
    """Six bounded skill ratings; matcher.py converts them to unit vectors."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    architectural_planning: float = Field(ge=0, le=1)
    ui_ux_design: float = Field(ge=0, le=1)
    full_stack_dev: float = Field(ge=0, le=1)
    ai_ml_systems: float = Field(ge=0, le=1)
    data_modeling: float = Field(ge=0, le=1)
    project_leadership: float = Field(ge=0, le=1)

    @field_validator("*")
    @classmethod
    def reject_non_finite_values(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("skill ratings must be finite numbers")
        return value

    def as_tuple(self) -> tuple[float, float, float, float, float, float]:
        return (
            self.architectural_planning,
            self.ui_ux_design,
            self.full_stack_dev,
            self.ai_ml_systems,
            self.data_modeling,
            self.project_leadership,
        )


class ProfileCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str = Field(min_length=2, max_length=100)
    department: str = Field(min_length=2, max_length=120)
    role_category: str = Field(min_length=2, max_length=60)
    skill_scores: SkillVector

    @field_validator("display_name", "department", "role_category")
    @classmethod
    def trim_nonempty_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("must not be blank")
        return normalized


class ProfileResponse(ProfileCreate):
    id: UUID


class MatchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile_id: UUID
    display_name: str
    department: str
    role_category: str
    compatibility_score: float = Field(ge=0, le=1)
    top_shared_strengths: list[str]
    complementary_skills: list[str]
    explanation: str
