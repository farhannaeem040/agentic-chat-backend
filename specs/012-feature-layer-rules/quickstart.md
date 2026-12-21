# Quickstart: Layer rules and test commands

Manual checks to confirm this feature works, once implemented. No database and no model
provider are needed for any step below.

## Prerequisites

- From a terminal, `cd backend`
- Packages already installed (`uv sync`), as for any other feature in this project

## 1. The one documented offline test command runs everything

```
uv run pytest
```

Expected: every test in `backend/tests/` runs and reports a result (pass, or a clearly named
failure) — none of them errors out for a missing database connection or a missing model
provider. The new `backend/tests/test_layer_rules.py` is included in this run.

## 2. The real scan passes, with the one known exception visible in the file

```
uv run pytest tests/test_layer_rules.py -v
```

Expected: both tests in the file pass —
`test_backend_app_follows_layer_rules` and the self-test (its exact name is decided in tasks.md).
Open `backend/tests/test_layer_rules.py` and find the `KNOWN_EXCEPTIONS` entry for
`api/ready.py` → `app.db.check`, with its comment pointing at this feature's spec.md (OPEN-1).

## 3. Prove the checker really catches a bad import (not just that today's code is clean)

This is already exercised by the self-test from step 2 — it plants a small fake file with a
forbidden import into a temporary folder and asserts the same checking logic reports it. To see
it fail on purpose, temporarily edit that planted file's import in the test to something the
rule allows, re-run the file from step 2, and confirm the self-test now fails (then undo the
edit).

## 4. Confirm a real new violation is caught and named

Temporarily add a forbidden import to any file under `backend/app/api/` — for example, add
`from app.agent.graph import build_graph` to the top of `backend/app/api/health.py` — then run:

```
uv run pytest tests/test_layer_rules.py -v
```

Expected: `test_backend_app_follows_layer_rules` fails, and the failure message names
`api/health.py` (or `app/api/health.py`, however the task implements the exact wording) and the
forbidden import `app.agent.graph`. Remove the line you added afterward and re-run to confirm the
test passes again.

## 5. The command is written down where a new developer would look

Open `CLAUDE.md` and `README.md`. Expected: both name `uv run pytest`, run from `backend/`, as
the one command that runs the project's entire offline test suite.
