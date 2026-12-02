from __future__ import annotations

from collections.abc import Iterable
from typing import Literal
from uuid import UUID

import numpy as np

from app.schemas import MatchResponse, ProfileResponse, SkillVector

MatchMode = Literal["similar", "complementary"]

DIMENSIONS: tuple[tuple[str, str], ...] = (
    ("architectural_planning", "architectural planning"),
    ("ui_ux_design", "UI/UX design"),
    ("full_stack_dev", "full-stack development"),
    ("ai_ml_systems", "AI/ML systems"),
    ("data_modeling", "data modeling"),
    ("project_leadership", "project leadership"),
)


def normalize_vector(skills: SkillVector) -> np.ndarray:
    """Return a unit-length vector, or a zero vector for an all-zero profile."""
    vector = np.asarray(skills.as_tuple(), dtype=np.float64)
    magnitude = float(np.linalg.norm(vector))
    if magnitude == 0:
        return np.zeros_like(vector)
    return vector / magnitude


def cosine_similarity(left: SkillVector, right: SkillVector) -> float:
    left_vector = normalize_vector(left)
    right_vector = normalize_vector(right)
    score = float(np.dot(left_vector, right_vector))
    return min(1.0, max(0.0, score))


def complementary_score(target: SkillVector, candidate: SkillVector) -> float:
    """Measure candidate strength in the target's skill gaps, scaled to [0, 1]."""
    target_values = np.asarray(target.as_tuple(), dtype=np.float64)
    candidate_values = np.asarray(candidate.as_tuple(), dtype=np.float64)
    gaps = 1.0 - target_values
    denominator = float(np.dot(gaps, gaps))
    if denominator == 0:
        return 0.0
    gains = np.maximum(candidate_values - target_values, 0.0)
    return min(1.0, max(0.0, float(np.dot(gains, gaps) / denominator)))


def _named_dimensions(values: Iterable[tuple[float, str]], limit: int = 3) -> list[str]:
    ranked = sorted(values, key=lambda item: (-item[0], item[1]))
    return [name for _, name in ranked[:limit]]


def build_match_response(
    target: ProfileResponse,
    candidate: ProfileResponse,
    mode: MatchMode,
) -> MatchResponse:
    target_values = target.skill_scores.as_tuple()
    candidate_values = candidate.skill_scores.as_tuple()
    shared = _named_dimensions(
        (min(own, theirs), label)
        for (_, label), own, theirs in zip(DIMENSIONS, target_values, candidate_values)
        if own >= 0.55 and theirs >= 0.55
    )
    complementary = _named_dimensions(
        (theirs - own, label)
        for (_, label), own, theirs in zip(DIMENSIONS, target_values, candidate_values)
        if theirs >= 0.6 and theirs > own
    )

    if mode == "similar":
        score = cosine_similarity(target.skill_scores, candidate.skill_scores)
        common = ", ".join(shared) if shared else "a broadly aligned skill profile"
        explanation = (
            f"{candidate.display_name} has a {score:.0%} skill-profile similarity with "
            f"{target.display_name}, with shared strength in {common}."
        )
    else:
        score = complementary_score(target.skill_scores, candidate.skill_scores)
        coverage = ", ".join(complementary) if complementary else "no standout skill gaps"
        explanation = (
            f"{candidate.display_name} can complement {target.display_name} by contributing "
            f"{coverage} (gap-coverage score {score:.0%})."
        )

    return MatchResponse(
        profile_id=candidate.id,
        display_name=candidate.display_name,
        department=candidate.department,
        role_category=candidate.role_category,
        compatibility_score=round(score, 6),
        top_shared_strengths=shared,
        complementary_skills=complementary,
        explanation=explanation,
    )


def rank_matches(
    target: ProfileResponse,
    candidates: Iterable[ProfileResponse],
    *,
    mode: MatchMode,
    limit: int,
    role_category: str | None = None,
) -> list[MatchResponse]:
    selected = (
        candidate
        for candidate in candidates
        if candidate.id != target.id
        and (role_category is None or candidate.role_category.casefold() == role_category.casefold())
    )
    matches = [build_match_response(target, candidate, mode) for candidate in selected]
    matches.sort(key=lambda result: (-result.compatibility_score, result.display_name.casefold(), str(result.profile_id)))
    return matches[:limit]
