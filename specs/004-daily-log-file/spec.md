# Feature Specification: Daily log file

**Feature Branch**: `004-daily-log-file`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Feature 1b3, Daily log file, from docs/nodes/01-project-base.md (BASE-9). Add only this on top of 1b2: 1. Every log line is also written to a file named logs/app-YYYY-MM-DD.log using the UTC date. A new file starts on the first line written on a new day. The same JSON line goes to the console and the file. 2. The folder for log files comes from an optional setting LOG_DIR, default \"logs\". The folder is created if it is missing. Log files are never committed to git. 3. If the log file cannot be opened, the app must still start and keep logging to the console. Add one small test for the file name and content (using a temporary folder, a fixed date, and then a changed date to prove a new file starts), and one test that no message text reaches the file. Do not add a database, Docker, login, models, new routes or packages. Keep the spec short and in plain English."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A day's logs can be found on disk later (Priority: P1)

Someone looking into what happened on a given day can open one predictable file and read every
log line the app wrote that day, instead of only having whatever is still visible on the console.

**Why this priority**: This is the entire point of the feature — logs that exist only on the
console are lost the moment the console closes. Everything else in this feature exists to make
this safe and automatic.

**Independent Test**: Start the app, call `/healthz`, then look in the log folder. A file named
for today's UTC date exists and contains the same JSON lines that were written to the console.

**Acceptance Scenarios**:

1. **Given** the app is running on a given UTC date, **When** it writes any log line, **Then**
   that exact line is also appended to a file named `app-YYYY-MM-DD.log` for that date, inside the
   configured log folder.
2. **Given** the app is still running when the UTC date changes, **When** it writes the first log
   line of the new day, **Then** that line goes into a new file named for the new date, and the
   previous day's file is left exactly as it was.

---

### User Story 2 - A broken log file never stops the app (Priority: P2)

Someone running the app in an environment where the log folder can't be written to (for example, a
read-only path, or a permissions problem) still gets a working app: it starts normally and keeps
logging to the console, even though it cannot write to a file.

**Why this priority**: Writing to a file is new, external, and can fail for reasons outside the
app's control. The app's core job — answering requests — must never depend on that succeeding.

**Independent Test**: Point the log folder at a location the app cannot write to, start the app,
and call `/healthz`. The app starts, the call succeeds, and the console still shows the log lines.

**Acceptance Scenarios**:

1. **Given** the configured log folder cannot be opened for writing, **When** the app starts,
   **Then** it still starts successfully and continues to log to the console.
2. **Given** that same situation, **When** a request is handled, **Then** the request still
   succeeds and its log line still reaches the console, even though no file could be written.

---

### Edge Cases

- What happens exactly when the UTC date changes while the app keeps running? The next log line
  starts a new file named for the new date; nothing more is written to the old day's file.
- What happens if the log folder setting is not given at all? It defaults to `logs`.
- What happens if the configured log folder doesn't exist yet? It is created automatically.
- What happens to log lines written during the period when the file could not be opened, if the
  underlying problem is later fixed? They are not retried or recovered; see Assumptions.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every log line the app writes MUST also be written to a file, in the same JSON form
  already used for the console (feature 1b2).
- **FR-002**: The log file's name MUST be `app-YYYY-MM-DD.log`, using the current UTC date.
- **FR-003**: When the UTC date changes while the app is running, the next log line MUST be
  written to a new file named for the new date; no further line is written to the previous day's
  file after that point.
- **FR-004**: The folder holding log files MUST be configurable through an optional setting,
  `LOG_DIR`; when it is not set, the folder MUST default to `logs`.
- **FR-005**: If the configured log folder does not already exist, the app MUST create it.
- **FR-006**: Log files MUST NOT be committed to git.
- **FR-007**: If the log file cannot be opened or written to, the app MUST still start
  successfully and MUST continue logging to the console without interruption.
- **FR-008**: The existing rule that logs at `INFO` level and above never contain message text, a
  prompt or a tool argument MUST hold for the file exactly as it already holds for the console.
- **FR-009**: One test MUST prove the file's name and content: using a temporary folder and a
  fixed date, one file is created with the expected lines; after the date is changed, a new,
  second file is created, and the first file's content is unchanged.
- **FR-010**: One test MUST prove the no-leak rule also holds for the file: a sample message text
  must not appear anywhere in the file's content.
- **FR-011**: The app MUST NOT gain a database, Docker setup, login, data models, a new route, or
  a new package as part of this feature.

### Key Entities

- **Log file**: one file per UTC calendar day, named by that date, holding the same JSON lines
  written to the console that day. The app only ever appends to it; it never reads a log file back.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every log line written while the app is running also appears, in the same form, in
  that day's log file on disk.
- **SC-002**: Looking in the log folder after the app has run across a day boundary shows one file
  per day, each containing only the lines written on that day.
- **SC-003**: When the log file cannot be written, the app still starts, still answers requests,
  and still logs to the console — zero crashes caused by the file problem.
- **SC-004**: The no-leak guarantee holds for the file exactly as it already does for the console,
  confirmed by the existing and new tests.

## Assumptions

- "Cannot be opened" covers ordinary environment problems such as a missing permission or an
  unwritable path; the exact set of underlying error types is an implementation detail left to
  planning.
- There is no catch-up or retry logic: if the file could not be opened, this run simply keeps
  logging to the console only, for its whole lifetime — nothing is buffered to write later.
- The UTC date used for the file name and for detecting a new day is read from the same clock the
  app already uses for its JSON log lines' `time` field (feature 1b2).
- A "changed date" in the required test is simulated by the test itself (for example, by
  controlling what date the code reads at that moment), not by waiting for real midnight.
- Everything out of scope for feature 1b2 (database, Docker, login, models, new routes, new
  packages) stays out of scope here too.
