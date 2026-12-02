import asyncio

import httpx

from app.main import app


def _request(method: str, path: str, **kwargs: object) -> httpx.Response:
    async def send() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(send())


def _profile(
    name: str,
    role: str,
    scores: tuple[float, float, float, float, float, float],
) -> dict:
    return {
        "display_name": name,
        "department": "IIT Roorkee",
        "role_category": role,
        "skill_scores": dict(
            zip(
                (
                    "architectural_planning",
                    "ui_ux_design",
                    "full_stack_dev",
                    "ai_ml_systems",
                    "data_modeling",
                    "project_leadership",
                ),
                scores,
            )
        ),
    }


def test_create_profile_and_get_profile() -> None:
    created_response = _request(
        "POST",
        "/profiles",
        json=_profile("Test Builder", "engineer", (0.8, 0.4, 0.7, 0.3, 0.5, 0.6)),
    )
    assert created_response.status_code == 201
    created = created_response.json()
    assert created["display_name"] == "Test Builder"
    assert _request("GET", f"/profiles/{created['id']}").json() == created


def test_invalid_skill_rating_is_rejected() -> None:
    payload = _profile("Invalid Rating", "designer", (1.2, 0.4, 0.7, 0.3, 0.5, 0.6))
    response = _request("POST", "/profiles", json=payload)
    assert response.status_code == 422


def test_similarity_matches_respect_role_filter() -> None:
    created = _request(
        "POST",
        "/profiles",
        json=_profile("Similarity Seeker", "student", (0.85, 0.5, 0.2, 0.1, 0.4, 0.7)),
    ).json()
    response = _request(
        "GET",
        f"/matches/{created['id']}",
        params={"mode": "similar", "role_category": "designer", "limit": 10},
    )
    assert response.status_code == 200
    matches = response.json()
    assert matches
    assert all(match["role_category"] == "designer" for match in matches)
    assert matches[0]["compatibility_score"] >= matches[-1]["compatibility_score"]
    assert matches[0]["explanation"]


def test_complementary_matches_surface_candidate_skill_gaps() -> None:
    created = _request(
        "POST",
        "/profiles",
        json=_profile("Studio Architect", "architect", (0.95, 0.82, 0.1, 0.1, 0.15, 0.45)),
    ).json()
    response = _request(
        "GET",
        f"/matches/{created['id']}",
        params={"mode": "complementary", "role_category": "engineer"},
    )
    assert response.status_code == 200
    matches = response.json()
    assert matches
    assert any("full-stack development" in match["complementary_skills"] for match in matches)
    assert all("can complement" in match["explanation"] for match in matches)


def test_missing_profile_returns_404() -> None:
    response = _request("GET", "/profiles/00000000-0000-0000-0000-000000000001")
    assert response.status_code == 404
    match_response = _request("GET", "/matches/00000000-0000-0000-0000-000000000001")
    assert match_response.status_code == 404
