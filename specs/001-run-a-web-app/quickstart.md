# Quickstart: Run a web app

This is the smallest possible start of the project: one FastAPI app, one route, one test.
Everything below runs from PowerShell, inside the `backend/` folder.

## How the project was first created

These commands were run once, to create the files this feature adds. A new developer does not
need to re-run them — they are here so it is clear where each file in `backend/` comes from.

```powershell
mkdir backend
cd backend
uv init --bare --name agentic-chat-backend       # creates only pyproject.toml, nothing else
uv add fastapi uvicorn                           # adds runtime dependencies, creates uv.lock
uv add --dev pytest httpx                        # adds dev dependencies (test tools)
# then the app/ and tests/ folders and files are created by hand, as listed in plan.md
```

## Prerequisites

- Python 3.12 available on the machine.
- `uv` installed (see [docs.astral.sh/uv](https://docs.astral.sh/uv/) for the install command for
  your platform; this feature does not cover installing `uv` itself).

## Install dependencies

Run from the `backend/` folder:

```powershell
uv sync
```

This reads `pyproject.toml` and `uv.lock`, creates a virtual environment, and installs exactly
the locked versions of `fastapi`, `uvicorn`, `pytest` and `httpx`. No `pip install` is run
directly (see [0006-use-uv.md](../../docs/decisions/0006-use-uv.md)).

## Start the app

Run from the `backend/` folder:

```powershell
uv run uvicorn app.main:app --reload
```

- `uv run` runs the command inside the project's virtual environment, without activating it
  manually.
- `uvicorn app.main:app` starts the ASGI server, pointing at the `app` object created in
  `backend/app/main.py`.
- `--reload` restarts the server automatically when a file changes (convenient while developing;
  not required for the app to work).

Leave this command running. Then open a browser to:

```text
http://localhost:8000/healthz
```

**Expected result**: the page shows exactly:

```json
{"status":"ok"}
```

(see [contracts/healthz.md](./contracts/healthz.md) for the full contract).

To stop the app, press `Ctrl+C` in the terminal where it is running.

## Run the test

In a separate terminal, from the `backend/` folder:

```powershell
uv run pytest
```

**Expected result**: pytest reports exactly one test collected, and it passes:

```text
1 passed
```

The test calls `GET /healthz` directly through FastAPI's `TestClient` (no need for the app to be
running separately first — `uv run pytest` works on its own).

## Done when

- `uv sync` completes with no errors.
- `uv run uvicorn app.main:app --reload` starts and keeps running with no error.
- `http://localhost:8000/healthz` shows `{"status":"ok"}` in the browser.
- `uv run pytest` reports one test, passed.

This matches the spec's Success Criteria (SC-001, SC-002, SC-003) and the roadmap's "Done when"
for Feature 1a.
