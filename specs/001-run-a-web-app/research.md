# Phase 0 Research: Run a web app

All technical choices for this slice were given directly by the plan's input, by
[CLAUDE.md](../../CLAUDE.md), and by decision
[0006-use-uv.md](../../docs/decisions/0006-use-uv.md). There were no open `NEEDS CLARIFICATION`
items in the Technical Context, so this phase records the rationale and alternatives for each
choice already made rather than resolving unknowns.

## Decision: Web framework is FastAPI, run by uvicorn

- **Decision**: Use FastAPI to define the app and route; run it with uvicorn.
- **Rationale**: CLAUDE.md fixes FastAPI as the project's web framework for every feature, and
  `docs/nodes/01-project-base.md` names `uvicorn app.main:app --reload` as the run command for
  this exact slice. There is no choice to make here — both are given.
- **Alternatives considered**: None evaluated; the framework is a project-wide decision made
  before this feature, not a per-feature choice.

## Decision: Packages are managed with uv, not pip or requirements.txt

- **Decision**: `backend/` is a `uv` project (`pyproject.toml` + `uv.lock`). Install with
  `uv sync`, run commands with `uv run`. No `requirements.txt`, no direct `pip install`.
- **Rationale**: Decision [0006](../../docs/decisions/0006-use-uv.md) already made this choice
  project-wide: one tool creates the virtual environment, installs packages and runs commands,
  consistently across machines (and later, the Dockerfile).
- **Alternatives considered**: `pip` + `requirements.txt` (rejected by 0006 before this feature;
  two tools instead of one, no lock file by default). `poetry` (not chosen by the project; would
  add a second convention alongside 0006's decision).

## Decision: Runtime dependencies are exactly `fastapi` and `uvicorn`

- **Decision**: `uv add fastapi uvicorn` for runtime; nothing else.
- **Rationale**: Slice 1a's only job is to serve one route. No config library, no ORM, no logging
  library — those are explicitly out of scope per the spec (FR-007) and arrive in later slices
  (1b onward, per `docs/nodes/01-project-base.md`).
- **Alternatives considered**: Adding `pydantic-settings` or `python-dotenv` now, to get ahead of
  Slice 1b. Rejected: CLAUDE.md's "Small Steps" principle and the spec's explicit out-of-scope
  list both say configuration is a later slice's job, not this one's.

## Decision: Dev dependencies are exactly `pytest` and `httpx`

- **Decision**: `uv add --dev pytest httpx`.
- **Rationale**: `pytest` runs the one test. FastAPI's `TestClient` is built on `httpx`, and
  recent FastAPI versions no longer bundle `httpx` as a transitive dependency, so it must be
  added explicitly for the test to call the app in-process without a running server.
- **Alternatives considered**: Using `requests` against a separately-started server instead of
  `TestClient`. Rejected: it would need the server already running during tests, which is slower,
  less repeatable, and not "one command runs every test offline" (CLAUDE.md, BASE-8, arriving in
  Slice 1e but already a project-wide value).

## Decision: File layout is `app/main.py`, `app/api/health.py`, `tests/test_health.py`

- **Decision**: As listed in the plan's Project Structure.
- **Rationale**: `docs/nodes/01-project-base.md`'s "Folders, and when each appears" table names
  exactly `backend/app/main.py` and `backend/app/api/` for Slice 1a. CLAUDE.md's layer rule
  ("`api/` routes only") puts the route in `app/api/`, not in `main.py` itself; `main.py` only
  creates the app and includes the router, keeping it thin per CLAUDE.md's "Graph node files stay
  thin" spirit applied to routes in general.
- **Alternatives considered**: Putting the route directly in `main.py` with no `api/` folder.
  Rejected: contradicts both the node doc's folder list and CLAUDE.md's layer rule that routes
  live in `api/`.

## Decision: One comment per doing-something line, plus a route header comment

- **Decision**: Every line that does something gets a trailing or leading comment with an example
  value (e.g. `# status = "ok"`). `health.py` opens with a header comment: the workflow, what the
  route returns, a sample input, a sample output.
- **Rationale**: CLAUDE.md requires this for all code and specifically for every API route. There
  is no reasonable alternative within this project's stated style.
- **Alternatives considered**: None — this is a direct, unambiguous instruction from CLAUDE.md.

**Output**: All Technical Context fields are resolved; no `NEEDS CLARIFICATION` markers remain.
