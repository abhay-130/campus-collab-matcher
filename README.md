# Campus Collab Matcher

**Author:** Abhay Kishor · IIT Roorkee · [abhaykishor.me](https://abhaykishor.me)

An explainable collaboration matcher for campus hackathons, design studios, and
research labs. It compares six normalized skill dimensions and can find either
similar collaborators or teammates who cover a profile's skill gaps.

## Architecture

```text
                       +----------------------+
                       | FastAPI JSON API     |
                       | profiles / matches   |
                       +----------+-----------+
                                  |
                  +---------------+---------------+
                  |                               |
       +----------v-----------+       +-----------v-----------+
       | Pydantic v2 schemas   |       | Matching engine       |
       | input validation      |       | NumPy cosine + gaps   |
       +----------------------+       +-----------------------+
                                                  |
                                       deterministic rationale

   PostgreSQL deployment schema (db/schema.sql)
   +--------------------+      +-----------------------------+
   | taxonomy_nodes     |      | student_profiles            |
   | parent_id adjacency|      | JSONB skill_scores          |
   | recursive CTE      |      | VECTOR(6) embedding         |
   +--------------------+      | B-tree + HNSW cosine indexes|
                               +-----------------------------+
```

The runnable API uses a seeded, process-local profile store so it starts with
only the dependencies in `requirements.txt`; created profiles are not persisted
across restarts and multiple workers do not share state. `db/schema.sql` defines
the PostgreSQL/pgvector persistence schema and indexes for deployment. Wire a
PostgreSQL repository into the API before using it as a multi-process production
service.

## Skill dimensions and matching

Each rating is a number from `0` to `1` for architectural planning, UI/UX
design, full-stack development, AI/ML systems, data modeling, or project
leadership. Ratings are L2-normalized when calculating cosine similarity.

- **similar** ranks profiles by cosine similarity and reports shared strengths.
- **complementary** scores a candidate's coverage of the target's skill gaps and
  reports the specific skills they can contribute.
- Equal scores are ordered deterministically by display name and profile ID.
  Explanations use the same inputs and are deterministic.

## Database schema

`db/schema.sql` enables `vector`, models skill taxonomy as an adjacency list for
recursive CTE traversal, and stores each profile's JSONB skill scores alongside
a six-dimensional `VECTOR(6)` embedding. It creates a composite B-tree index on
`(role_category, department)` and an HNSW cosine index using
`vector_cosine_ops`. This schema is the PostgreSQL deployment contract; the
local demo API does not connect to a database.

## API

Run the API locally and open `/docs` for the interactive OpenAPI page.

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/profiles` | Validate and create a profile (`201`) |
| `GET` | `/profiles/{profile_id}` | Retrieve a profile (`404` if unknown) |
| `GET` | `/matches/{profile_id}` | Rank matches; accepts `role_category`, `mode` (`similar` or `complementary`), and `limit` (`1`–`50`) |

Match responses include a bounded compatibility score, shared strengths,
complementary skills, and a human-readable explanation. Invalid payloads and
query parameters return FastAPI's standard `422` response.

## Query benchmark

The representative filtered top-10 plan in
[`benchmarks/query_optimization.md`](benchmarks/query_optimization.md) shows
410 ms before indexing and 19 ms with the composite B-tree and HNSW indexes.
These are illustrative timings, not measurements from this workspace; actual
plans depend on data, selectivity, PostgreSQL configuration, and pgvector
version. Validate with `EXPLAIN (ANALYZE, BUFFERS)` on the target dataset.

## Local setup

Python 3.10+ is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
uvicorn app.main:app --reload
```

To prepare PostgreSQL, install pgvector on the server and apply
`db/schema.sql` using a role with permission to create the `vector` extension.
