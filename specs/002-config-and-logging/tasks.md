# Tasks: Config and logging

**Input**: Design documents from `/specs/002-config-and-logging/`

**Prerequisites**: [plan.md](./plan.md) (required), [spec.md](./spec.md) (required for user stories),
[research.md](./research.md), [quickstart.md](./quickstart.md)

**Tests**: Included — the user explicitly asked for one test per behavior.

## Scope

Task numbers (T001–T009) match the exact order the user gave them, not the usual
Setup → Foundational → User-Story-by-priority grouping. Every task still carries the `[Story]`
label of the user story it serves, or no label when it is Setup/shared/Polish work, so story
tracing stays accurate even though the display order is the user's literal list rather than a
story-grouped one. Nothing was added beyond the user's 9 items; nothing from them was dropped.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 or US2); no label for Setup/Polish work

## Tasks

- [ ] T001 Add the one new runtime dependency: from `backend/`, run `uv add pydantic-settings`.
      Check: `backend/pyproject.toml` lists `pydantic-settings` under `dependencies`, and
      `backend/uv.lock` is updated.

- [ ] T002 [P] [US1] Create `backend/app/core/__init__.py` (empty) and `backend/app/core/config.py`
      with one class, `Settings(BaseSettings)`, with one required field `app_env`, declared with
      `validation_alias="APP_ENV"` so errors name `APP_ENV` exactly (one of `local`, `test`, `prod`), reading from the environment and a local `.env`
      file, per [research.md](./research.md#settings-how-configuration-is-read). Also create
      `backend/.env.example` containing `APP_ENV=` with a comment and no real value, per FR-002.
      Check: `uv run python -c "from app.core.config import Settings"` succeeds.

- [ ] T003 [P] [US2] Create `backend/app/core/logging.py` with `setup_logging()` (configures the
      standard library `logging` module, called once at startup) and one small helper function
      that is the only place allowed to log request facts (e.g. method, path, status code) — its
      parameters must have no slot for message text, prompt text, or tool arguments, per
      [research.md](./research.md#logging-how-the-no-leak-rule-is-enforced).
      Check: `uv run python -c "from app.core.logging import setup_logging"` succeeds.

- [ ] T004 Change `backend/app/main.py` to build `Settings()` at startup (do not catch the error: a
      missing `APP_ENV` stops the app and the error names `APP_ENV`, per FR-003/FR-004), call `setup_logging()` once at
      startup (producing one startup log line), and call the Task 3 helper once per request
      (producing one log line per request). Depends on T002 and T003.
      Check: `uv run python -c "from app.main import app; print(app)"` succeeds with `APP_ENV` set
      in the shell, e.g. `$env:APP_ENV = "local"`.

- [ ] T005 Create `backend/tests/conftest.py` with an autouse fixture that sets `APP_ENV=test`
      before every test, so `backend/tests/test_health.py` (unchanged from Feature 1a) keeps
      passing offline without a real `.env` file. Depends on T002 and T004.
      Check: from `backend/`, `uv run pytest tests/test_health.py` still passes.

- [ ] T006 [US1] Create `backend/tests/test_config.py`: with `APP_ENV` removed (e.g.
      `monkeypatch.delenv("APP_ENV", raising=False)`) and the `.env` file disabled for the test,
      assert building `Settings(_env_file=None)` raises an error whose text contains `APP_ENV` (capital letters). Depends on T002.
      Check: from `backend/`, `uv run pytest tests/test_config.py` passes.

- [ ] T007 [US2] Create `backend/tests/test_logging.py`: using the real app startup and one
      `client.get("/healthz")` call, capture log output with pytest's `caplog` fixture, and assert
      a sample piece of text (standing in for a message) never appears anywhere in that captured
      output. Depends on T003, T004, and T005.
      Check: from `backend/`, `uv run pytest tests/test_logging.py` passes.

- [ ] T008 Run `uv run pytest` from `backend/` and confirm every test passes (Feature 1a's test plus
      T006 and T007). Then start the app twice to see both behaviors: once with `APP_ENV` unset
      (`uv run uvicorn app.main:app --reload`, expect it to fail and name `APP_ENV`), and once with
      it set (`$env:APP_ENV = "local"` then the same command, expect normal startup and
      `http://localhost:8000/healthz` to show `{"status": "ok"}` as in Feature 1a). Depends on
      T001–T007.
      Check: all tests pass; both startup attempts show the expected behavior.

- [ ] T009 Update `docs/status.md` ("Where we are" / "Next step") and mark the `1b` row `done` in
      `docs/roadmap.md`. Depends on T008.
      Check: `docs/roadmap.md`'s `1b` row reads `done`; `docs/status.md` reflects Feature 1b.

## Dependencies & Execution Order

- T001 has no dependencies — start immediately.
- T002 depends on T001 (it imports `pydantic-settings`). T003 uses only the standard library, so it
  depends on nothing. They touch different files, so they can run in parallel (`[P]`).
- T004 depends on both T002 and T003 (it imports `Settings` and `setup_logging`).
- T005 depends on T002 (needs `Settings`/`APP_ENV` to exist conceptually) and T004 (the app must
  already fail/succeed based on `APP_ENV` for the fixture to matter).
- T006 depends only on T002.
- T007 depends on T003, T004, and T005 (it needs the real startup, the logging helper, and a
  working test environment).
- T008 depends on all of T001–T007. T009 depends on T008.

### Parallel Opportunities

- T002 `[US1]` and T003 `[US2]` can be done at the same time — different files, no shared code.
- T006 `[US1]` and T007 `[US2]` touch different test files, but T007 has more prerequisites
  (T003, T004, T005); T006 can start as soon as T002 is done.

## Parallel Example

```text
# T002 after T001, T003 any time:
Task: "Create backend/app/core/config.py (Settings, APP_ENV) and backend/.env.example"   # T002
Task: "Create backend/app/core/logging.py (setup_logging + helper)"                        # T003
```

## Implementation Strategy

Follow the task numbers in order: T001 → T009. T002/T003 may be done together since they are
independent; everything else is a straight line because each later task wires together, tests, or
reports on the work before it. Stop after T008 to confirm both behaviors work before touching the
docs in T009.
