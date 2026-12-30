# Implementation Plan: Connection per role and database check

**Branch**: `018-role-connection` (work stays on `main`) | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/018-role-connection/spec.md`

## Summary

A new file, `app/db/cxi.py`, turns a role into the name of its setting (`monitor` gives
`MONITOR_DB_URL`), reads that setting, and builds an encrypted connection to `CXI_PDM` or `CXI_SEM`. A small
script, `scripts/check_cxi.py`, uses it to run `SELECT 1` in both databases for one role. Nothing in the chat
calls it yet.

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: SQLAlchemy, as today. One new package, `pymssql`, the SQL Server driver
([research.md](./research.md), Decision 1). `python-dotenv` is already installed through
`pydantic-settings` and becomes a direct dependency (Decision 4).

**Storage**: SQL Server, read only. No change to PostgreSQL and no migration.

**Testing**: `uv run pytest` from `backend/`, offline, with a fake connection.

**Target Platform**: Windows for development, Linux container. The driver was tested on both.

**Project Type**: Web service, backend only.

**Performance Goals**: None. A good check takes under a second for each database.

**Constraints**: A database that does not answer is reported within 5 seconds. No part of the connection
string in any message or log.

**Scale/Scope**: One new app file, one script, small edits elsewhere.

## Constitution Check

| # | Principle | Status | Notes |
|---|---|---|---|
| 1 | Spec First | PASS | Delivers SQL-1, SQL-2 and SQL-3. |
| 2 | Model Proposes, Code Decides | PASS | The role picks the connection in plain code. No model is involved. |
| 3 | Denied Stops, Writes Run Once | N/A | No steps or writes. |
| 4 | Tool Results Are Data | N/A | No tools yet. |
| 5 | State Lives In Our Tables | PASS | CXI is only read. |
| 6 | Free, Repeatable Tests | PASS | A fake connection, and never the developer's `.env`. |
| 7 | Private By Default | PASS | Fixed messages only. The driver's own text is never shown (Decision 5). |
| 8 | Simple And Readable | PASS | Plain functions and one small dataclass. |
| 9 | Small Steps | PASS | No query from the model, no route, no change to the chat. |

Checked again after the design: no change.

## Project Structure

### Documentation (this feature)

```text
specs/018-role-connection/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/cxi-connection.md
└── tasks.md        # made later by /speckit-tasks
```

### Source Code (repository root)

```text
README.md                        # the CXI settings, how to run the check, how to add a role
backend/
├── pyproject.toml, uv.lock      # pymssql, python-dotenv
├── .env.example                 # ADMIN_DB_URL and USER_DB_URL, empty, with an explanation
├── .env                         # the same two names, empty; the developer fills them in
├── app/db/cxi.py                # NEW: role to setting, connection, check of both databases
├── scripts/check_cxi.py         # NEW: the command
└── tests/
    ├── conftest.py              # tests never read the developer's .env for a CXI setting
    ├── test_cxi_connection.py   # NEW: roles, settings, connection options, no leaks
    ├── test_check_cxi.py        # NEW: the command's output and exit code
    └── test_settings_sync.py    # names ending in _DB_URL are role settings, not Settings fields
docs/
├── roadmap.md                   # row 4c done
└── status.md
```

`main.py`, `Settings`, the routes, the graph and the Dockerfile do not change.

**Structure Decision**: The code lives in `app/db/`, the only layer that may talk to a database. No layer rule
changes. How the `query_data` tool reaches it is decided in feature 10a.

## Notes for the tasks

* Tests replace `create_engine` with a fake. They check the options passed to it (encryption, time limit,
  database), because a wrong option would only show against a real server.
* Each failure test puts a marker in the server, login and password, and looks for it in the output and the
  logs. One case must raise an error whose own text holds the marker.
* The `.env` edit is done by a script that adds the two names and prints no values.

## Complexity Tracking

No violations.
