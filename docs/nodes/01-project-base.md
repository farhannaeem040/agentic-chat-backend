# Feature 1: Project base and graph skeleton

**Nodes:** all of them, as empty functions (from 1d).

## Purpose
Build the foundation in five tiny slices. After each slice the app still runs, so you can read and understand it before the next one. At the end, a request goes in and a fixed reply comes out through the whole graph. Every later feature replaces one empty node.

## Slice 1a: Run a web app
* Create `backend/` as a uv project (`pyproject.toml`), with `app/main.py` and one route file `app/api/health.py`.
* `GET /healthz` returns `{"status": "ok"}`.
* One test calls it.
* Run command (from `backend/`): `uv run uvicorn app.main:app --reload`, then open `http://localhost:8000/healthz`.
* Test command: `uv run pytest`.

## Slice 1b: Config and logging
* BASE-1: Configuration comes from environment variables, kept in a local `.env`.
* BASE-3: Logs are JSON. Every response carries `X-Request-ID` and the same id is in the log line. At INFO level logs never hold message text.

## Slice 1c: Database
* BASE-6: PostgreSQL runs in Docker Compose, with a `Dockerfile` for the app. Alembic creates the first tables: `threads`, `messages`, `runs`.
* BASE-2: `GET /readyz` fails when the database is down.
* Run command: `docker compose up --build`.

## Slice 1d: State and empty graph
* BASE-4: The graph has one node per box on the picture, with the same names. Each empty node returns the state unchanged.
* BASE-5: The state is one dataclass: `user_id`, `message`, `context`, `plan`, `step_index`, `results`, `replan_count`, `status`, `answer`.
* `POST /api/v1/chat` with `{"message": "..."}` returns a fixed reply, for example `{"reply": "Not built yet"}`.

## Slice 1e: Layer rules and test commands
* BASE-7: A unit test enforces the layer rules (see `CLAUDE.md`).
* BASE-8: One command runs every test offline. No model is needed yet.

## Folders, and when each appears
* 1a: `backend/app/main.py`, `backend/app/api/`
* 1b: `backend/app/core/`
* 1c: `backend/app/db/`, `backend/migrations/`, `docker-compose.yml`, `Dockerfile`
* 1d: `backend/app/agent/` with `nodes/`
* Later features add `tools/`, `policy/`, `safety/`, `llm/` and `services/` when they are first needed.

## Done when
`docker compose up` starts the app and the database, the refund message returns the fixed reply, and the tests pass.
