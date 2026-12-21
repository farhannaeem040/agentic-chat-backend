---

description: "Task list for feature 1c4, App in Docker"
---

# Tasks: App in Docker

**Input**: Design documents from `specs/008-app-docker/` (plan.md, spec.md, research.md, quickstart.md — no `data-model.md` or `contracts/`, this feature adds no entity and no new API route)

**Tests**: Automated and offline: FR-010/FR-011 (the image never gets `.env` baked in, in `test_dockerignore.py`). Manual only, by design, because they need Docker Desktop: FR-002 through FR-006 and FR-008 (the app container starting, waiting for `db`, reaching it, publishing its port, writing logs the host can read), FR-009 (the host workflow still works), and FR-012 (running the migration inside the container) — checked in T006, T007 and T008.

**Organization**: Grouped by user story (US1 = run the whole backend with one command, US2 = create the tables without installing anything on the host, US3 = never bake a secret into the image), per spec.md's priorities P1/P2/P3. All paths are relative to `backend/`, since Docker commands (`docker compose ...`) and `uv` commands both run from there.

## Phase 1: Setup

No new dependency or project initialization is needed — every package this feature needs (`uv`, Python 3.12) is pulled by the Dockerfile itself, not added to `pyproject.toml`. Setup is folded into Phase 2 below, since the Dockerfile and `.dockerignore` are both prerequisites every user story needs before any container can be built safely.

---

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: Both tasks below must be done before any user story's container can be built.

- [X] T001 [P] Create `backend/.dockerignore` per research.md §2, with one pattern per line: `.env` (the real secret file), `.env.*` (covers `.env.example` and any future variant such as `.env.local`, so no file in the `.env` family ever enters the build context), `.venv`, `logs`, `__pycache__`, `.pytest_cache`, `tests`, `.git`, `specs`. A comment above the file explaining its purpose (keeping secrets and dev-only files out of the image), and a short comment on the `.env`/`.env.*` lines naming why. Check: `cat backend/.dockerignore` shows all eight patterns, one per line.
- [X] T002 Create `backend/Dockerfile`, single stage, no multi-stage build, per research.md §1 and the plan's Technical Context. Lines, in order, each with a comment naming what it does and an example value:
  - `FROM python:3.12-slim` — the base image, e.g. a slim Debian with Python 3.12 and no extra OS packages.
  - `COPY --from=ghcr.io/astral-sh/uv:0.13.4 /uv /bin/uv` — copies the `uv` binary from Astral's own image, pinned to `0.13.4` (the version installed on this machine — `uv --version`). If that exact tag does not exist when this is built, use the nearest `0.13.x` tag instead and say so in this line's comment.
  - `WORKDIR /app` — every later instruction runs from `/app` inside the image, e.g. `COPY . .` lands at `/app`.
  - `ENV PYTHONUNBUFFERED=1` — Python's stdout/stderr are not buffered, so `docker compose logs app` shows lines as they're printed, e.g. the startup log line from `setup_logging`.
  - `COPY pyproject.toml uv.lock ./` — copies only the two files `uv sync` needs first, e.g. `pyproject.toml` and `uv.lock`, so this layer is cached and reused on later builds unless a dependency changes.
  - `RUN uv sync --frozen --no-dev` — installs exactly what `uv.lock` pins (e.g. `fastapi`, `sqlalchemy`, `alembic`, `psycopg[binary]`, `pydantic-settings`, `uvicorn`), `--frozen` so it never tries to update the lock file, `--no-dev` so `pytest`/`httpx` are left out of the image.
  - `COPY . .` — copies the rest of the app's source, e.g. `app/`, `migrations/`, `alembic.ini`, honoring `.dockerignore` from T001 so `.env` and the rest never get copied.
  - `ENV PATH="/app/.venv/bin:$PATH"` — puts the virtualenv `uv sync` just created (e.g. `/app/.venv/bin/uvicorn`) ahead of the system Python on `PATH`, so plain `uvicorn ...` in the next line finds it.
  - `EXPOSE 8000` — documents that the container listens on port 8000; informational only, does not by itself publish the port (that's `docker-compose.yml`'s job, T003).
  - `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]` — the command the container runs by default, e.g. starts serving `GET /healthz` on `0.0.0.0:8000` inside the container.
  Check: `docker build -t agentic-chat-backend-app-check backend` (run from the repo root) finishes with no error.

**Checkpoint**: The image can be built on its own; `backend/docker-compose.yml` does not yet know how to build or run it.

---

## Phase 3: User Story 1 - Run the whole backend with one command (Priority: P1) 🎯 MVP

**Goal**: `docker compose up --build` from `backend/` starts both the database and the app, and the app answers `/healthz` and `/readyz` successfully.

**Independent Test**: With Docker running and nothing else installed, run `docker compose up --build` from `backend/`, then call `GET /healthz` and `GET /readyz` and see both succeed (quickstart.md steps 1–3).

### Implementation for User Story 1

- [X] T003 [US1] Edit `backend/docker-compose.yml`: add a new service, `app`, alongside the existing `db` service (do not change `db`). Per research.md §3 and §4:
  - `build: .` — builds from `backend/Dockerfile` (T002), using `backend/` as the build context.
  - `depends_on: db: condition: service_healthy` — the app container does not start until `db`'s existing `pg_isready` healthcheck reports healthy (FR-003).
  - `env_file: .env` — loads every setting from the developer's own `backend/.env` (e.g. `APP_ENV`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `LOG_DIR`), unchanged.
  - `environment: POSTGRES_HOST: db` and `POSTGRES_PORT: "5432"`, placed after `env_file` so Compose applies them on top and they win — a comment here explains why: inside Compose the database is reachable at the service name `db` on its container port `5432`, never at the `127.0.0.1`/custom-port values `.env` holds for running on the host (FR-006).
  - `ports: - "127.0.0.1:8000:8000"` — publishes the app's port 8000 to the developer's own machine only, never to the wider network (FR-007).
  - `volumes: - ./logs:/app/logs` — bind-mounts `backend/logs` on the host to `/app/logs` inside the container (matching `WORKDIR /app` from T002 and the default `LOG_DIR=logs`), so daily log files are readable from the host without entering the container (FR-008).
  Check: `docker compose config` (run from `backend/`) prints the merged config with both `db` and `app` services, `app` showing `POSTGRES_HOST: db` and `POSTGRES_PORT: "5432"` even though `backend/.env` holds different values for those two keys.

### Manual check for User Story 1 (Docker running)

- [X] T004 [US1] By hand, with Docker Desktop running (quickstart.md steps 1–3): stop any host-run `uvicorn` first (it also uses port 8000); run `docker compose up --build` from `backend/`; confirm `docker compose ps` shows `db` healthy and `app` running, with `app` not starting until `db` was healthy; call `GET http://127.0.0.1:8000/healthz` and confirm success; call `GET http://127.0.0.1:8000/readyz` and confirm success, proving the app reached the database at `db:5432`, not `127.0.0.1`. Check: all three steps match quickstart.md's expected outcomes.
- [X] T005 [US1] By hand, continuing from T004 (quickstart.md step 5): look in `backend/logs` on the host machine (no shell into the container) and confirm today's `app-YYYY-MM-DD.log` file is there, containing the requests from T004. Check: the file exists and is readable with a plain text editor.

**Checkpoint**: User Story 1 is fully functional and independently testable — the whole backend runs from one command, with logs reachable from the host.

---

## Phase 4: User Story 2 - Create the tables without installing anything on the host (Priority: P2)

**Goal**: A developer can create the three tables from feature 1c3 by running the migration command inside the already-running app container.

**Independent Test**: With both containers running (from User Story 1) and the tables not yet created, run `docker compose exec app alembic upgrade head` and confirm the tables appear; confirm `/readyz` still succeeds afterward (quickstart.md step 4).

### Manual check for User Story 2 (Docker running)

- [X] T006 [US2] By hand, continuing from T004/T005, with both containers still running (quickstart.md step 4): run `docker compose exec app alembic upgrade head`; confirm it succeeds (creating the tables if they did not already exist, or doing nothing per 1c3's idempotence guarantee if they did); call `GET http://127.0.0.1:8000/readyz` again and confirm it still succeeds. Check: both steps match quickstart.md's expected outcome. (No new code: this story only exercises the Alembic setup already built in feature 1c3, now reachable through `docker compose exec`.)

**Checkpoint**: User Stories 1 and 2 both work independently — the backend runs, and its tables can be created, entirely through Docker.

---

## Phase 5: User Story 3 - Never bake a secret into the built image (Priority: P3)

**Goal**: An automated, offline check fails on its own if the file that excludes `.env` from the build is ever missing or edited to stop excluding it.

**Independent Test**: Run the automated suite offline; the check passes today (T001's `.dockerignore` already excludes `.env`), and would fail if that line were removed.

### Tests for User Story 3

- [X] T007 [P] [US3] Create `backend/tests/test_dockerignore.py`: one offline test asserting `backend/.dockerignore` exists; a second assertion reading its lines and confirming at least one line, after stripping whitespace, is exactly `.env` (FR-011). No database connection, no Docker. Check: `uv run pytest tests/test_dockerignore.py -v` passes.

**Checkpoint**: All three user stories are independently functional.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T008 By hand, with both containers still running, or restarted (quickstart.md step 6): run `docker compose down` from `backend/`; confirm it stops both containers. Then run `docker compose up -d` again and wait until `docker compose ps` shows `db` healthy and `app` running; confirm the tables from T006 are still there (`docker compose exec db sh -c 'psql -U $POSTGRES_USER -d $POSTGRES_DB -c "\dt"'` lists `threads`, `messages`, `runs`) and `GET http://127.0.0.1:8000/healthz` succeeds (SC-003); then run `docker compose down` once more. Then run `uv run uvicorn app.main:app --reload` directly on the host (quickstart.md step 7) and confirm `GET /healthz` and `GET /readyz` both still succeed, reaching the database at `127.0.0.1:${POSTGRES_PORT}` as before this feature (FR-009). Check: both steps match quickstart.md's expected outcomes.
- [X] T009 Run the full offline suite: from `backend/`, `uv run pytest`. Check: every test passes, including `test_dockerignore.py` alongside all tests from earlier features.
- [X] T010 Update `docs/status.md` (new entry for 1c4: the app runs in Docker, closing slice 1c) and mark the 1c4 row `done` in `docs/roadmap.md`. Check: `git diff docs/status.md docs/roadmap.md` shows both changes.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Folded into Phase 2 — nothing to do on its own.
- **Foundational (Phase 2)**: No dependencies — start immediately. Blocks every user story (T003 needs T002's `Dockerfile` to `build: .` against; a safe build needs T001's `.dockerignore` in place first).
- **User Story 1 (Phase 3)**: Depends on Foundational (T001, T002).
- **User Story 2 (Phase 4)**: Depends on User Story 1's T004/T005 (both containers must already be up and reachable before `docker compose exec app ...` has anything to run against).
- **User Story 3 (Phase 5)**: Depends only on Foundational's T001 (the `.dockerignore` file must exist for the test to read); independent of US1/US2 — could run in parallel with Phase 3/4.
- **Polish (Phase 6)**: Depends on all three user stories being complete.

### Parallel Opportunities

- T001 and T002 can be written in parallel (different files; T002 does not need T001 to exist to be written, only to be built safely).
- T007 (US3's test) can be written in parallel with all of Phase 3/4, since it only depends on Phase 2's T001 having run.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2 (Foundational).
2. Complete Phase 3 (User Story 1) — the whole backend runs from one command. **STOP and VALIDATE** with T004/T005's manual checks.
3. This alone delivers the feature's primary value: the backend runs anywhere Docker runs, closing slice 1c.

### Incremental Delivery

1. Foundational → `Dockerfile` and `.dockerignore` exist, image builds.
2. User Story 1 → `docker compose up --build` works end-to-end (MVP).
3. User Story 2 → tables can also be created through the container (low extra cost — no new code, one more manual check).
4. User Story 3 → the secret-exclusion safety net, independent of the other two.
5. Polish → host workflow reconfirmed, full suite green, docs updated.
