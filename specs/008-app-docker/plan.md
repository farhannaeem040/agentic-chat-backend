# Implementation Plan: App in Docker

**Branch**: `008-app-docker` | **Date**: 2026-12-20 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/008-app-docker/spec.md`

## Summary

Add `backend/Dockerfile` (single stage, `python:3.12-slim`, `uv` copied in from its own pinned image, dependencies installed from `uv.lock` with `uv sync --frozen --no-dev`, app code copied in, started with `uvicorn app.main:app --host 0.0.0.0 --port 8000`) and `backend/.dockerignore` (keeps `.env`, `.venv`, `logs`, caches, tests, `.git` and `specs` out of the build context). Add a second service, `app`, to `backend/docker-compose.yml`: built from that Dockerfile, waiting for `db`'s healthcheck, reading `backend/.env` via `env_file` but overriding `POSTGRES_HOST=db` and `POSTGRES_PORT=5432` so it always reaches the database over the Compose network, publishing port 8000 on `127.0.0.1` only, and mounting `./logs:/app/logs` so the host can read the daily log files. One new offline test confirms `.dockerignore` excludes `.env`. No new routes, tables, production server, reverse proxy or CI — `/healthz` and `/readyz` (from 1a/1c2) and the Alembic migration (from 1c3) already exist and are only exercised through the container in the quickstart.

## Technical Context

**Language/Version**: Python 3.12 inside the container image (matching `requires-python = ">=3.12"` in `pyproject.toml`); the host continues to use whatever Python 3.12+ `uv` manages, unchanged by this feature

**Primary Dependencies**: `uv` 0.13.4 (copied into the image from `ghcr.io/astral-sh/uv:0.13.4`, the same version installed on the developer's machine — see research.md §1); no new Python package dependency is added

**Storage**: PostgreSQL via Docker Compose (already running as the `db` service since 1c1); this feature adds no schema and no new tables

**Testing**: pytest, fully offline for the automated suite (one new test reads `.dockerignore` as a text file); the container build and the two health checks are exercised only by the manual quickstart, which needs Docker

**Target Platform**: Linux containers (via Docker Desktop on the developer's Windows machine); the image itself targets `linux/amd64` or `linux/arm64` depending on the host, with no platform-specific code added

**Project Type**: Backend-only web service (FastAPI); this feature adds no API route, only a way to run the existing app in a container

**Performance Goals**: N/A — a one-time image build plus a long-running process restart; no request-path code changes

**Constraints**: The app container MUST NOT start serving until `db` reports healthy (enforced by `depends_on: condition: service_healthy`); the built image MUST NOT contain `.env` or any other file holding a real secret; running `uv run uvicorn` directly on the host MUST keep working unchanged

**Scale/Scope**: One Dockerfile, one `.dockerignore`, one edited `docker-compose.yml`, one new test file — no multi-stage build, no image-hardening, no orchestration beyond Compose

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **1. Spec First** — PASS. This plan follows `specs/008-app-docker/spec.md`, itself derived from `docs/nodes/01-project-base.md` (BASE-6, "1c4 App in Docker: a `Dockerfile` for the app. Run: `docker compose up --build`").
- **2. The Model Proposes, Code Decides** — N/A. No model/LLM involvement in this feature.
- **3. Denied Stops, Writes Run Once** — N/A. No approval flow or write-permission logic is touched; this feature runs no new row-writing code.
- **4. Tool Results Are Data** — N/A. No tool-calling code is touched.
- **5. State Lives In Our Tables** — N/A for this feature specifically (it adds no schema), but it does not weaken the principle: the containerized app still uses the same `Settings`/`get_engine()` path as every other feature.
- **6. Free, Repeatable Tests** — PASS. The one new automated test (`test_dockerignore.py`) reads a text file and runs fully offline, no Docker and no model provider involved.
- **7. Private By Default** — PASS, and this feature's main point: FR-010/FR-011 and research.md §2 keep `.env` (and therefore the real database password) out of the built image entirely; `.env.example` (no secret) is also excluded for simplicity, per research.md §3.
- **8. Simple And Readable** — PASS. Single-stage Dockerfile, no orchestration beyond Compose's existing `depends_on`/healthcheck pattern, a comment on every line that does something, as this feature's own instructions require.
- **9. Small Steps** — PASS. One feature, closing slice 1c, building directly on 1c1–1c3; `docs/status.md` will be updated at the end (in tasks.md, not this plan).

**Result**: PASS, no violations. Complexity Tracking table left empty.

## Project Structure

### Documentation (this feature)

```text
specs/008-app-docker/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── quickstart.md         # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit-tasks — not created by this command)
```

No `data-model.md`: this feature introduces no new entity and no schema change — `threads`, `messages` and `runs` already exist from 1c3, untouched here. No `contracts/`: this feature adds no new API route or other external interface; `/healthz` and `/readyz` already exist and keep their existing contracts unchanged. Both are skipped for the same reason 1c3 skipped `contracts/` — the plan workflow's own guidance says to skip an artifact that does not apply to the feature.

### Source Code (repository root)

```text
backend/
├── Dockerfile                            # new: single-stage image build for the app
├── .dockerignore                         # new: keeps .env, .venv, logs, caches, tests, .git, specs out of the build
├── docker-compose.yml                    # changed: adds the "app" service alongside the existing "db" service
├── app/                                  # unchanged — no code edits, only how it is packaged and started
│   ├── main.py                           # unchanged — already defines /healthz and /readyz
│   ├── core/config.py                    # unchanged — Settings already reads POSTGRES_HOST/POSTGRES_PORT
│   └── db/connection.py                  # unchanged — get_engine() already builds the address from Settings
├── migrations/                           # unchanged — same Alembic setup from 1c3, now also runnable via `docker compose exec app`
└── tests/
    └── test_dockerignore.py              # new: .dockerignore exists and lists a line that is exactly ".env"
```

**Structure Decision**: Everything new lives beside the existing files in `backend/` (Option 1 single-project style, same as 1c1–1c3 — no separate frontend, no additional top-level project). `Dockerfile` and `.dockerignore` sit next to `docker-compose.yml`, matching where Docker tooling conventionally looks for them by default (the build context is `backend/` itself). No existing file under `app/` is modified — this feature only changes how the already-working app is built, started and reached.

## Phase 0 — Research

See [research.md](research.md). The decisions: pin the image's `uv` to the same `0.13.4` the developer has locally via `ghcr.io/astral-sh/uv:0.13.4` (§1); keep `.env` (and, for simplicity, `.env.example`) out of the build context entirely rather than trying to allow one and exclude the other at a finer grain (§2); override only `POSTGRES_HOST`/`POSTGRES_PORT` for the `app` service rather than maintaining a second `.env` file, since those are the only two values that differ between "on the host" and "inside Compose" (§3); rely on Compose's existing `depends_on: condition: service_healthy` (already proven by the `db` service's own healthcheck since 1c1) rather than custom wait-for-it logic (§4); mount `./logs:/app/logs` as a bind mount, matching the existing host-relative `LOG_DIR=logs` default, rather than a named volume, so the files are trivially readable from the host (§5).

## Phase 1 — Design

- No `data-model.md` and no `contracts/`: see Project Structure above for why both are skipped.
- [quickstart.md](quickstart.md): the automated-test command (`uv run pytest`) plus the manual Docker walkthrough — stop any host `uvicorn`, `docker compose up --build`, check `/healthz` and `/readyz`, run the migration inside the container, confirm today's log file is on the host, `docker compose down`, then confirm `uv run uvicorn` on the host still works — matching SC-001 through SC-006.

## Constitution Check (post-design)

Re-evaluated against the completed `research.md` and `quickstart.md`: no new violations. The design adds no code under `app/`, keeps the single existing database connection path (`Settings` + `get_engine()`) for both host and container runs (Principle 5's spirit, even though this feature adds no schema), and the secret-exclusion test is enforced by code, never left as a manual convention (Principle 7, same pattern 1c3 used for the settings-sync check). **Result**: PASS, no violations, Complexity Tracking remains empty.

## Complexity Tracking

> No entries — Constitution Check has no violations to justify.
