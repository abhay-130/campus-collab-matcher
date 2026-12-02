from __future__ import annotations

from uuid import UUID, uuid4, uuid5, NAMESPACE_URL

from fastapi import FastAPI, HTTPException, Query, status

from app.matcher import MatchMode, rank_matches
from app.schemas import MatchResponse, ProfileCreate, ProfileResponse, SkillVector

app = FastAPI(
    title="Campus Collab Matcher",
    description="Explainable skill-based matching for campus, studio, and research teams.",
    version="1.0.0",
)

_profiles: dict[UUID, ProfileResponse] = {}


def _seed_profile(
    slug: str,
    display_name: str,
    department: str,
    role_category: str,
    skill_scores: tuple[float, float, float, float, float, float],
) -> ProfileResponse:
    payload = ProfileCreate(
        display_name=display_name,
        department=department,
        role_category=role_category,
        skill_scores=SkillVector(
            architectural_planning=skill_scores[0],
            ui_ux_design=skill_scores[1],
            full_stack_dev=skill_scores[2],
            ai_ml_systems=skill_scores[3],
            data_modeling=skill_scores[4],
            project_leadership=skill_scores[5],
        ),
    )
    return ProfileResponse(id=uuid5(NAMESPACE_URL, f"campus-collab-matcher:{slug}"), **payload.model_dump())


def _load_seed_profiles() -> None:
    seeds = (
        ("aanya-architect", "Aanya Sharma", "Architecture and Planning", "architect", (0.95, 0.55, 0.15, 0.10, 0.35, 0.75)),
        ("kabir-designer", "Kabir Mehta", "Design", "designer", (0.45, 0.96, 0.35, 0.20, 0.30, 0.65)),
        ("riya-engineer", "Riya Nair", "Computer Science and Engineering", "engineer", (0.15, 0.40, 0.96, 0.68, 0.78, 0.55)),
        ("dev-researcher", "Dev Patel", "Data Science", "researcher", (0.20, 0.25, 0.62, 0.94, 0.91, 0.45)),
        ("meera-planner", "Meera Joshi", "Civil Engineering", "engineer", (0.88, 0.38, 0.22, 0.18, 0.72, 0.62)),
        ("arjun-studio", "Arjun Verma", "Architecture and Planning", "designer", (0.76, 0.82, 0.28, 0.16, 0.42, 0.70)),
    )
    for seed in seeds:
        profile = _seed_profile(*seed)
        _profiles[profile.id] = profile


_load_seed_profiles()


@app.post("/profiles", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
def create_profile(profile: ProfileCreate) -> ProfileResponse:
    created = ProfileResponse(id=uuid4(), **profile.model_dump())
    _profiles[created.id] = created
    return created


@app.get("/profiles/{profile_id}", response_model=ProfileResponse)
def get_profile(profile_id: UUID) -> ProfileResponse:
    profile = _profiles.get(profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile


@app.get("/matches/{profile_id}", response_model=list[MatchResponse])
def get_matches(
    profile_id: UUID,
    role_category: str | None = Query(default=None, min_length=2, max_length=60),
    mode: MatchMode = Query(default="similar"),
    limit: int = Query(default=10, ge=1, le=50),
) -> list[MatchResponse]:
    profile = _profiles.get(profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return rank_matches(
        profile,
        _profiles.values(),
        mode=mode,
        limit=limit,
        role_category=role_category,
    )
