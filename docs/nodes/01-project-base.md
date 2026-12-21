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
* BASE-1: Configuration comes from environment variables, kept in a local `.env`. A missing required setting stops the app and names it.
* BASE-3 (part): At INFO level logs never hold message text. One helper writes the request log line.

## Slice 1b2: JSON logs and request id
* BASE-3 (rest): Logs are JSON. Every response carries `X-Request-ID` and the same id is in the log line.

## Slice 1b3: Daily log file
* BASE-9: Every log line is also written to a file named `logs/app-YYYY-MM-DD.log`, using the UTC date. A new file starts on the first line of a new day. The same JSON line goes to the console and the file, through the same helper, so the no-leak rule still holds. The `logs/` folder is not in git.

## Slice 1c: Database, in four small steps
* 1c1 Postgres in Docker: BASE-6, a `docker-compose.yml` with PostgreSQL only. Run: `docker compose up -d`. The app still runs with `uv run`.
* 1c2 Connect and readyz: the app connects to PostgreSQL. BASE-2: `GET /readyz` fails when the database is down.
* 1c3 Migrations and first tables: Alembic creates `threads`, `messages`, `runs`.
* 1c4 App in Docker: a `Dockerfile` for the app. Run command: `docker compose up --build`.

## Slice 1d: State and empty graph, in three small steps
* 1d1 State and one node: BASE-5, the state is one dataclass: `user_id`, `message`, `context`, `plan`, `step_index`, `results`, `replan_count`, `status`, `answer`. A graph with one node (Reply to user) sets `answer` to `Not built yet`. A test runs the graph. No route yet.
* 1d2 All empty nodes: BASE-4, the graph has the 11 nodes of the main path, in a straight line, with the names from the picture: `check_input`, `context_builder`, `planner`, `check_plan`, `executor`, `check_permission`, `run_tool`, `check_tool_result`, `compare_to_plan`, `check_output`, `reply_to_user`. Each empty node returns the state unchanged, and `reply_to_user` still sets the fixed answer. Gateway, Model gateway and LLM are not graph nodes (they sit around the graph). The branch nodes (Denied, Say no and log it, Human approval, Recheck then write once, Sort the failure, Replan, Stop and hand over) arrive with their own features, together with their branches. The place of `compare_to_plan` follows the picture and may move in feature 10.
* 1d3 Chat route: `POST /api/v1/chat` with `{"message": "..."}` returns a fixed reply, for example `{"reply": "Not built yet"}`. The route calls a service in `app/services/`, and the service runs the graph.

## Slice 1e: Layer rules and test commands
* BASE-7: A unit test enforces the layer rules (see `CLAUDE.md`).
* BASE-8: One command runs every test offline. No model is needed yet.

## Folders, and when each appears
* 1a: `backend/app/main.py`, `backend/app/api/`
* 1b: `backend/app/core/`
* 1c: `backend/app/db/`, `backend/migrations/`, `docker-compose.yml`, `Dockerfile`
* 1d: `backend/app/agent/` with `nodes/`
* Later features add `tools/`, `policy/`, `safety/` and `llm/` when they are first needed.

## Done when
`docker compose up` starts the app and the database, the refund message returns the fixed reply, and the tests pass.
