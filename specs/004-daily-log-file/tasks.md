---

description: "Task list template for feature implementation"
---

# Tasks: Daily log file

**Input**: Design documents from `/specs/004-daily-log-file/`

**Prerequisites**: plan.md, spec.md, research.md, quickstart.md

**Tests**: Requested explicitly (FR-009, FR-010; item 5 below).

**Scope**: The user gave an exact, ordered list of seven items. Task numbers T001–T007 match that
order literally, rather than being grouped into Setup/Foundational/User-Story phases, following
the same precedent used for features 1b and 1b2. `[US1]` marks work for "a day's logs can be found
on disk later" (spec User Story 1, P1); `[US2]` marks work for "a broken log file never stops the
app" (User Story 2, P2). `DailyFileHandler` (T002) and the main.py wiring (T003) serve both
stories at once — per the task-generation rule for an item used by multiple stories, each is
labeled with the earliest (P1) story it serves. T004 (test setup) and T006/T007 (verification,
docs) carry no story label, the same as the Setup/Polish-style tasks in 1b and 1b2.

## Tasks

- [X] T001 [P] [US1] Change `backend/app/core/config.py`: add an optional field, `log_dir: str =
  Field(default="logs", validation_alias="LOG_DIR")` (e.g. `Settings().log_dir == "logs"`, or
  `"custom-logs"` if `LOG_DIR=custom-logs` is set). Add one commented-out line to
  `backend/.env.example`, e.g. `# LOG_DIR=logs`.
  **Check**: from `backend/`, with `APP_ENV` set, `uv run python -c "from app.core.config import Settings; print(Settings(_env_file=None).log_dir)"` prints `logs`.

- [X] T002 [P] [US1] Change `backend/app/core/logging.py`: add `class DailyFileHandler(logging.Handler)`
  with `_current_date: date | None = None` and `_file = None` starting state. Its `emit(record)`
  wraps its entire body in `try`/`except Exception: return` (so a file problem — e.g. a bad
  `LOG_DIR` — never escapes and never reaches the console handler or the caller). Inside the
  `try`: compute `record_date = datetime.fromtimestamp(record.created, tz=timezone.utc).date()`
  (e.g. `date(2026, 12, 20)`); if it differs from `self._current_date` (including on the first
  call), call `self.close()` if a file is open, then `os.makedirs(self.log_dir, exist_ok=True)`
  (e.g. `log_dir="logs"`), open `os.path.join(self.log_dir, f"app-{record_date.isoformat()}.log")`
  (e.g. `"logs/app-2026-12-20.log"`) in append mode with `encoding="utf-8"`, and update
  `self._current_date`/`self._file`; then write `self.format(record) + "\n"` to the open file and
  call `.flush()`. Add a `close()` method that closes `self._file` if open and clears both
  attributes. Change `setup_logging(log_dir: str = "logs")` to take `log_dir` as a plain parameter
  and, only if not already present (same `if not logger.handlers:`-style idempotency used for the
  console handler), create one `DailyFileHandler(log_dir)` with `JsonFormatter()` and add it to
  the `"app"` logger alongside the existing `StreamHandler`.
  **Check**: from `backend/`, `uv run python -c "from app.core.logging import DailyFileHandler, setup_logging; print('ok')"` prints `ok`.

- [X] T003 [US1] Change `backend/app/main.py`: change the existing `setup_logging()` call to
  `setup_logging(settings.log_dir)` (e.g. `setup_logging("logs")`). Add two lines to the top-level
  `.gitignore`: `logs/` and `backend/logs/`.
  **Check**: from `backend/`, with `APP_ENV` set, `uv run python -c "from app.main import app; print('ok')"` prints `ok`; from the repo root, `git check-ignore -v backend/logs/app-2026-12-20.log` prints a match against the new `.gitignore` line.

- [X] T004 [P] Change `backend/tests/conftest.py`: before the existing `APP_ENV` line, add
  `import tempfile` and set `os.environ["LOG_DIR"] = tempfile.mkdtemp()` (e.g.
  `"C:\\Users\\...\\AppData\\Local\\Temp\\tmpabcdefg"`) at module level, so it runs before any test
  module's `from app.main import app` line, and the real `backend/logs/` folder is never touched
  by the test suite.
  **Check**: from `backend/`, `uv run pytest tests/test_health.py -v` still passes (proving the
  existing suite is unaffected).

- [X] T005 Create `backend/tests/test_log_file.py` with three tests, using `tmp_path` and a
  `DailyFileHandler` constructed directly (not through the app) so each test fully controls the
  date and the folder: (1) `[US1]` build one `DailyFileHandler(str(tmp_path))`, call
  `handler.emit()` with a fake `LogRecord` whose `created` is a timestamp for `2026-12-20`, then
  with one for `2026-12-21`; assert both `tmp_path/app-2026-12-20.log` and
  `tmp_path/app-2026-12-21.log` exist, and that the first file's content captured right after the
  first `emit()` call is unchanged after the second; (2) `[US1]` using `TestClient(app)`, call
  `/healthz` with a sample message text in a header (same `SAMPLE_TEXT` pattern as
  `test_logging.py`), then read today's file under the test's `LOG_DIR` (from `conftest.py`) and
  assert the sample text does not appear in it; (3) `[US2]` set `log_dir` to
  `str(tmp_path / "blocker" / "sub")` where `tmp_path / "blocker"` is first created as a plain
  *file* (so the path can never be a valid directory), build a `DailyFileHandler` with it, call
  `emit()` with a normal record, and assert it raises nothing and the handler's `_file` stays
  `None` — proving a broken `LOG_DIR` is swallowed, not propagated.
  **Check**: from `backend/`, `uv run pytest tests/test_log_file.py -v` shows all three tests passing.

- [X] T006 Run the full suite and the app manually. **Check**: from `backend/`, `uv run pytest -v`
  shows every test passing (features 1a, 1b, 1b2, and this feature's). Then, with `APP_ENV` set,
  `uv run uvicorn app.main:app --reload`, and in another terminal
  `curl.exe -s -i http://localhost:8000/healthz`; open `backend/logs/app-<today's UTC date>.log`
  and confirm it contains that request's JSON log line. Stop the app, then from the repo root run
  `git status --porcelain` and confirm `backend/logs/` does not appear (it is ignored, not
  untracked).

- [X] T007 Update `docs/status.md` (describe what 1b3 added) and mark the `1b3` row in
  `docs/roadmap.md` as done. **Check**: `git diff docs/status.md docs/roadmap.md` shows the
  intended text.

## Dependencies & Execution Order

- T001, T002 and T004 touch different files and depend on nothing in this feature — all three can
  run in parallel (`[P]`).
- T003 depends on T001 (needs `settings.log_dir` to exist) and T002 (needs the new
  `setup_logging(log_dir)` signature and `DailyFileHandler` to call).
- T005 depends on T001, T002, T003 and T004: its tests exercise the real `DailyFileHandler`
  directly and, for part (2), the real wired-up app — and `conftest.py` (T004) must already be in
  place before any test module imports the app.
- T006 depends on T001–T005 (it runs everything together).
- T007 depends on T006 (the docs should describe what was actually verified working).

## Parallel Example

```text
# T001, T002 and T004 touch different files and have no dependency on each other:
Task: "Add log_dir to Settings in backend/app/core/config.py"
Task: "Add DailyFileHandler to backend/app/core/logging.py"
Task: "Set LOG_DIR to a temp folder in backend/tests/conftest.py"
```

## Implementation Strategy

Do the tasks in order, T001 to T007, confirming each Check before starting the next — the same
approach used for features 1b and 1b2. User Story 1 (a day's logs land in a file) is complete and
independently checkable after T001–T003 and part (1)/(2) of T005; User Story 2 (a broken log file
never stops the app) is complete and independently checkable after T002 and part (3) of T005.
