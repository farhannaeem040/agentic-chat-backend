# Feature 1: Project base and graph skeleton

**Nodes:** all of them, as empty functions.

## Purpose
Build the foundation once: the web app, the database, logging, and the whole graph with every node as an empty function that passes the state through. A request goes in and a fixed reply comes out. Every later feature replaces one empty node.

## Input and output
* In: `POST /api/v1/chat` with `{"message": "..."}`
* Out: a fixed reply, for example `{"reply": "Not built yet"}`

## Rules
* BASE-1: Configuration comes from environment variables, kept in a local `.env`.
* BASE-2: `GET /healthz` says the app is up. `GET /readyz` fails when the database is down.
* BASE-3: Logs are JSON. Every response carries `X-Request-ID` and the same id is in the log line. At INFO level logs never hold message text.
* BASE-4: The graph has one node per box on the picture, with the same names. Each empty node returns the state unchanged.
* BASE-5: The state is one dataclass: `user_id`, `message`, `context`, `plan`, `step_index`, `results`, `replan_count`, `status`, `answer`.
* BASE-6: PostgreSQL runs in Docker Compose. Alembic creates the first tables: `threads`, `messages`, `runs`.
* BASE-7: A unit test enforces the layer rules (see `CLAUDE.md`).
* BASE-8: Tests run offline with the `fake` model provider.

## Folders created
`backend/app/` with `api/`, `services/`, `agent/` (with `nodes/`), `tools/`, `policy/`, `safety/`, `llm/`, `db/`, `core/`, plus `backend/tests/`, `docker-compose.yml`, `Dockerfile`.

## Done when
`docker compose up` starts the app and the database, the refund message returns the fixed reply, and `pytest` passes.
