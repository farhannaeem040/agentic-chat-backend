# Phase 0 Research: Daily log file

## Decision: `DailyFileHandler` is a `logging.Handler` subclass, not a third-party rotating handler

**Rationale**: The standard library ships `logging.handlers.TimedRotatingFileHandler`, which can
roll over daily, but its file-naming and rollover-timing rules are its own and don't match the
spec's exact requirement (`app-YYYY-MM-DD.log`, rolling on the UTC date taken from each record,
not on a wall-clock timer). A small custom `Handler` subclass is simpler to read and to make match
the spec exactly, and still uses only the standard library — no new package.

**Alternatives considered**: `logging.handlers.TimedRotatingFileHandler` with `when="midnight"` and
`utc=True` — rejected: its rollover is driven by a background timer tied to when the process
started, not by the date on each record, which makes the "fixed date, then changed date" test
(FR-009) awkward to drive deterministically; a custom handler that simply compares
`record.created`'s UTC date to the currently open file's date is both simpler and easier to test.

## Decision: the file's open/closed state is tracked as two plain attributes on the handler

**Rationale**: `self._current_date: date | None` and `self._file: TextIO | None`, both starting as
`None`. On each `emit()`, compute `record_date` from `record.created`; if it differs from
`self._current_date` (including the first call, when it is `None`), close `self._file` if it is
open, then try to open `log_dir/app-{record_date.isoformat()}.log` in append mode and update both
attributes. This is the simplest state a C# developer would recognize as "which file (if any) is
currently open."

**Alternatives considered**: Re-deriving today's date and re-opening the file on every single
`emit()` call regardless of whether the date changed — rejected: works, but reopens (and
re-appends to) the same file on every log line for no reason; tracking the open file is both more
efficient and clearer about intent.

## Decision: `emit()` catches every exception itself and never re-raises

**Rationale**: Python's logging framework does not protect a logger's other handlers from one
handler's `emit()` raising — an uncaught exception there can propagate out of the `logger.info()`
call itself, right out of the request middleware. FR-007 requires the app to keep running and keep
logging to the console no matter what goes wrong with the file, so `emit()` wraps its entire body
(making the directory, opening the file, writing the line) in one `try`/`except Exception: return`.
The console's own `StreamHandler` is a completely separate handler object and is never touched by
this, so console logging is unaffected either way.

**Alternatives considered**: Catching only `OSError` around the `open()` call — rejected: it is
simpler and safer to guarantee "never raises" for the whole method than to enumerate every kind of
error a filesystem operation could produce (permissions, a full disk, a bad path, antivirus
locking a file, etc.).

## Decision: no retry suppression — a failing `LOG_DIR` is retried on every log line

**Rationale**: The spec's Assumptions already say there is no catch-up or retry logic; the
simplest behavior consistent with that is to just try again on the next line. If the folder is
genuinely unwritable for the life of the process, every attempt fails the same cheap way (one
`os.makedirs` plus one failed `open()`) and the console keeps working regardless — there's no
real cost to retrying, so there's no need for a "give up after the first failure" flag.

**Alternatives considered**: A sticky `self._broken = True` flag that skips all future attempts
after the first failure — rejected as unnecessary complexity (Principle 8) for a cost that doesn't
exist: each retry is cheap, and the simplest code is "just try again."

## Decision: `log_dir` reaches `setup_logging()` as a plain parameter, not read from `Settings` inside `logging.py`

**Rationale**: Matches the pattern already used for `request_id` in feature 1b2 and the project's
layering (`core/config.py` owns settings; `core/logging.py` must not import `Settings` itself to
stay a small, independent module). `main.py` already builds `settings = Settings()` at startup, so
it simply calls `setup_logging(settings.log_dir)`.

**Alternatives considered**: Having `setup_logging()` import and construct its own `Settings()` —
rejected: two different `Settings()` instances for one process is confusing, and it couples
`logging.py` to `config.py` for no benefit.

## Decision: the "unwritable `LOG_DIR`" test blocks the path with a file, not with OS permissions

**Rationale**: `chmod`-based permission removal is unreliable on Windows (the primary dev
platform here) and often doesn't block a process running as the file's owner/administrator either.
A portable, deterministic way to make a path unusable on every OS is to create a plain *file* at
the path that would need to be a *directory* — for example `tmp_path / "blocker"` as a file, then
`log_dir = tmp_path / "blocker" / "sub"`. `os.makedirs()` on that raises `NotADirectoryError` (or
`FileExistsError`, depending on OS) every time, which `emit()`'s broad `except Exception` already
handles, without needing any OS-specific permission APIs.

**Alternatives considered**: `os.chmod(path, 0o000)` — rejected: unreliable on Windows and when
tests run as an administrator; the blocking-file technique works the same way on every platform
this project runs tests on.

## Decision: `conftest.py` sets `LOG_DIR` to a fresh `tempfile.mkdtemp()` path at module level

**Rationale**: Exactly the same reasoning already applied to `APP_ENV` in feature 1b: `app.main`
builds `Settings()` (and now calls `setup_logging(settings.log_dir)`) at *import* time, so the
environment variable must already be set before any test module's `from app.main import app`
line runs — a fixture function would run too late. `tempfile.mkdtemp()` also already creates the
directory, so `DailyFileHandler`'s own `os.makedirs(..., exist_ok=True)` has nothing to do for the
ordinary test run, and the real repository's `logs/` folder is never touched by the test suite.

**Alternatives considered**: Using pytest's own `tmp_path` fixture for this — rejected: `tmp_path`
is a per-test fixture, not available at module import time, which is exactly the problem this
needs to avoid (the same reason `APP_ENV` isn't set with a fixture either).
