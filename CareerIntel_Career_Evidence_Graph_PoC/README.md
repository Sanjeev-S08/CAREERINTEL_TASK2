# CareerIntel – Career Evidence Graph Benchmark PoC

## 1. Project overview

A focused proof of concept comparing:

- PostgreSQL – relational database management system.
- Neo4j Community Edition – persistent property graph database.
- NetworkX – Python graph analysis library with in-memory storage.

The project models a fictional candidate's skills, experience, projects,
achievements, claims, evidence sources, approval decisions and version history.

This is a functional PoC, not a production-ready application or a statistically
controlled performance benchmark.

## 2. Prerequisites

- Python 3.10 or later.
- Docker Desktop or Docker Engine with Docker Compose.
- Git (optional, for version control).

## 3. Installation and setup

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create your local environment configuration:

```bash
cp .env.example .env
```

The Python scripts load database settings from the project-root `.env` file using `python-dotenv`. Docker Compose also reads this file. The `.env` file is excluded from Git. These credentials are for local development only.


Start the database services:

```bash
docker compose up -d
docker compose ps
```

### Database connections

**PostgreSQL**

- Host: `localhost`
- Port: `55432`
- Database: `careerintel`
- Username: `careerintel`
- Password: `careerintel`

Default connection string:

```text
postgresql://careerintel:careerintel@localhost:55432/careerintel
```

Optional environment variable:

```bash
export POSTGRES_DSN="postgresql://careerintel:careerintel@localhost:55432/careerintel"
```

**Neo4j Community Edition**

- Browser: http://localhost:7474
- Bolt URI: `bolt://localhost:7687`
- Username: `neo4j`
- Password: `careerintel_password`

Optional environment variables:

```bash
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="careerintel_password"
```

These are local PoC credentials. Change them before any non-local deployment.

## 4. Run the original PoCs

Run from the project root with the virtual environment activated:

```bash
python networkx/poc.py
python postgres/poc.py
python neo4j/poc.py
```

The scripts write their JSON outputs to:

```text
outputs/
  networkx_output.json
  postgres_output.json
  neo4j_output.json
```

## 5. Run the benchmarks

The benchmark uses a separate fictional candidate, `BENCH-001`, so it does
not overwrite the original sample candidate, `CAND-001`.

Run the benchmark initializer:

```bash
python benchmark/benchmark.py
```

Run each technology benchmark:

```bash
python -m benchmark.networkx_benchmark
python -m benchmark.postgres_benchmark
python -m benchmark.neo4j_benchmark
```

Benchmark result files:

```text
benchmark/results/
  benchmark_status.json
  networkx_benchmark.json
  postgres_benchmark.json
  neo4j_benchmark.json
```

Each benchmark tests claim retrieval, updating the Python skill claim,
and prevention of a duplicate logical claim.

## 6. Data model and design

Core entities:

- Candidate
- CareerItem (Skill, Experience, Project, Achievement)
- CareerClaim
- EvidenceSource
- ClaimApproval
- ClaimVersion

Important relationships include:

- Candidate HAS_CLAIM CareerClaim
- CareerClaim DESCRIBES CareerItem
- CareerClaim SUPPORTED_BY EvidenceSource
- CareerClaim HAS_APPROVAL ClaimApproval
- CareerClaim HAS_VERSION ClaimVersion
- Project USES_SKILL Skill

The ER diagram is available at `docs/erd.png`, with its source at
`docs/erd.mmd`.

Logical claim identity:

```text
(candidate_id, claim_type, normalized claim_key)
```

Updates should preserve the stable claim ID and creation timestamp, update
the modification timestamp, increment the version and retain the previous
claim value.

Duplicate prevention differs by technology:

- PostgreSQL: database uniqueness constraint and `ON CONFLICT`.
- Neo4j: stable-ID uniqueness constraints and transactional application-level
  logical-key checking in the benchmark.
- NetworkX: application-level graph inspection.

Semantic similarity should flag possible duplicates for human clarification;
ambiguous claims should not be silently merged.

`APPROVED` means user-approved, not independently verified.

## 7. Benchmark methodology and limitations

The current benchmark scripts use five repetitions and report median
operation timings.

The recorded timings are preliminary observations, not a controlled
performance ranking. NetworkX runs in memory, while PostgreSQL and Neo4j
include database communication and transaction overhead.

The implementations do not yet provide identical execution paths or p95
measurements. Do not claim a performance winner from the current results.

A more rigorous benchmark should use identical workloads, warm-up runs,
consistent connection handling, larger datasets, more repetitions, median
and p95 measurements, and documented hardware and software versions.

See `comparison_report.md` for the comparison and recorded results.

## 8. Licensing and cost

- PostgreSQL: PostgreSQL License.
- Neo4j Community Edition: GPLv3.
- NetworkX: 3-clause BSD License.

Review the applicable licences and dependency licences before production
or proprietary-product adoption.

No paid APIs are required for this local PoC.

## 9. Stopping services and reset

Stop containers while preserving database volumes:

```bash
docker compose down
```

Start them again later:

```bash
docker compose up -d
```

**Destructive reset:** the following command removes database volumes and
permanently deletes the local PostgreSQL and Neo4j container data:

```bash
docker compose down -v
```

Do not run the destructive reset unless you intentionally want to erase
the local database data.

## 10. Recommendation

Use PostgreSQL as the authoritative persistent source for candidate profiles,
claims, evidence, approval decisions and revisions.

Use NetworkX for graph analysis and visualisation. Introduce Neo4j only if
actual product requirements demonstrate that frequent multi-hop graph queries
justify operating and synchronising a second database.
---

# CareerIntel Round 2 – Career Evidence API

## 11. Overview

Round 2 extends the original PoC with a PostgreSQL-backed FastAPI
service for managing career claims and supporting evidence.

PostgreSQL is the authoritative source of truth.

Core capabilities:
- Claim proposal and evidence storage.
- Claim lifecycle and review management.
- Claim revision and version history.
- User-level data isolation.
- Semantic duplicate detection for human review.
- Approved-claim evidence retrieval.
- Transactional event outbox.

Round 2 does not use Neo4j, FAISS or SHAP.

## 12. Configuration and setup

Activate the virtual environment:

```bash
source .venv/bin/activate
pip install -r requirements.txt

```

Start PostgreSQL:

```bash
docker compose up -d postgres
```

## 13. Run the API

```bash
python -m uvicorn app.main:app --reload
```

- Health: http://127.0.0.1:8000/health
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json

## 14. API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/claims/proposals` | Create claims and evidence |
| GET | `/claims` | Retrieve user claims |
| PATCH | `/claims/{claim_id}` | Edit claims and create revisions |
| POST | `/claims/{claim_id}/review` | Review claim lifecycle |
| POST | `/claims/batch-approve` | Batch approval |
| GET | `/claims/duplicates` | List possible duplicates |
| POST | `/claims/duplicates/{duplicate_id}/review` | Review duplicate candidates |

## 15. Claim lifecycle

Supported types: role, achievement, skill, responsibility, credential and education.

Allowed transitions:
- provisional to approved or rejected
- approved to disputed

Rejected and disputed are terminal states. Approved means user-approved for reuse; it does not mean independently verified.

## 16. Evidence retrieval and duplicate detection

Duplicate detection flags possible matches for human review and never automatically merges claims.

Evidence retrieval currently accepts a precomputed query embedding and model name. It returns top-k approved claims for the requested user with supporting evidence. A query-text embedding adapter and the team embedding configuration are still required for full integration.

## 17. Events and mock mode

Claim changes are recorded in a PostgreSQL event outbox. The publisher supports pending-event retrieval, injected publisher delivery and simulated publishing in mock mode.

Mock mode currently covers event publishing only. PostgreSQL remains required. The production event broker and payload contract require team confirmation.

## 18. Tests

Run the suite with `python -m pytest -q`.

Tests cover claim APIs, review lifecycle, duplicate detection, evidence retrieval and event publishing.

## 19. Taxonomy research

O*NET and ESCO are being considered for future skill and occupation normalization. See `docs/taxonomy_research.md`. Taxonomy matching is not claim verification.

## 20. Pending integration decisions

- Embedding model and dimensions.
- Duplicate similarity threshold.
- Query-text embedding provider.
- Event broker and payload contract.
- Scope of mock mode for external dependencies.

These decisions require team confirmation before full external integration can be claimed.
