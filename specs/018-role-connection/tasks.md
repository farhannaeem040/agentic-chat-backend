---

description: "Task list for feature 4c, Connection per role and database check"
---

# Tasks: Connection per role and database check

**Input**: Design documents from `/specs/018-role-connection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cxi-connection.md, quickstart.md

**Tests**: Required by the spec (FR-015, SC-003, SC-004, SC-006, SC-007).

**Organization**: Grouped by user story. The whole suite passes at the end of every phase.

**Rules**: SQL-1, SQL-2 and SQL-3 in `docs/nodes/17-query-data.md`. FR-002 is delivered and tested in feature 10a
(SQL-13), because nothing in the chat connects before that.

**For every task**: follow the style rules in `CLAUDE.md` (a comment with an example value on each line
that does something, plain loops, full type hints). Run commands from `backend/`. Never print a value
from `backend/.env`. No test may read that file for a CXI setting or open a real connection.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1 to US4 from spec.md

---

## Phase 1: Setup

- [X] T001 Run `uv add pymssql python-dotenv`, which updates `backend/pyproject.toml` and `backend/uv.lock`.
  **Check**: `uv run python -c "import pymssql, dotenv"` works, and `uv run pytest` passes.
- [X] T002 Add the two settings (FR-014, research.md Decision 4):
  - `backend/.env.example`: empty `ADMIN_DB_URL=` and `USER_DB_URL=`, with comments: optional, secret, the form
    from contracts/cxi-connection.md, the codes for special characters, and how to add a role.
  - `backend/.env`: add the same two empty lines with a script that prints no values and leaves out a name that
    is already there. The script confirms that every other line is unchanged, and prints only yes or no.
  - `backend/tests/test_settings_sync.py`: names ending in `_DB_URL` are left out of the comparison with
    `Settings`. A new test, `test_role_settings_are_documented`, checks that both names are in `.env.example` and
    have no value there. Another checks that no `Settings` field ends in `_DB_URL`.
  **Check**: both files list the same names, and `uv run pytest` passes.

---

## Phase 2: Foundational (blocks every story)

- [X] T003 Create `backend/app/db/cxi.py` with a header comment and the settings part (data-model.md):
  - `CXI_DATABASES = ["CXI_PDM", "CXI_SEM"]`, `ENV_FILE = ".env"`, and the exception `CxiConnectionError`.
  - `setting_name_for_role(role: str) -> str`: the whole role must match `[a-z][a-z0-9_]*`, or it raises
    `CxiConnectionError("The role name is not valid.")` (FR-003). It returns the role in capital letters, then
    `_DB_URL` (FR-001). No list of roles in the code.
  - `_read_setting(name: str) -> str`: the environment first, also when the value there is empty, then
    `dotenv_values(ENV_FILE, interpolate=False)`. Missing or empty raises `CxiConnectionError("<NAME> is not set.")`
    (FR-009). It never tries another name (FR-004).
  **Check**: `uv run pytest tests/test_layer_rules.py` passes.
- [X] T004 In `backend/tests/conftest.py`, add an automatic fixture that points `cxi.ENV_FILE` at a file that does
  not exist, and removes every environment variable ending in `_DB_URL` for the test (FR-015, SC-006).
  **Check**: `uv run pytest` passes.

**Checkpoint**: a role gives a setting. Nothing connects yet.

---

## Phase 3: User Story 1 - Each role reaches CXI with its own login (P1) 🎯 MVP

**Goal**: one command shows that a role can open both databases.

**Independent Test**: `uv run pytest tests/test_cxi_connection.py tests/test_check_cxi.py`

- [X] T005 [US1] Create `backend/tests/test_cxi_connection.py`. Replace `cxi.create_engine` with a fake that records
  its arguments:
  - `admin` uses the login in `ADMIN_DB_URL`, and `user` the login in `USER_DB_URL` (FR-001).
  - One setting gives an address for `CXI_PDM` and one for `CXI_SEM` (FR-005). A database name written in the
    setting is replaced.
  - The options are exactly `encryption="require"`, `tds_version="7.4"` and `login_timeout=4` (FR-008).
  - A password written with codes, for example `p%40ss`, reaches the fake as `p@ss`.
  - The environment wins over the `.env` file, and the file is used when the environment has no value. Use a
    temporary file.
  - `check_cxi_databases("admin")` runs only `SELECT 1`, once in each database, and gives two answered results
    in order (FR-006, FR-011).
  **Check**: they fail, because the functions do not exist yet.
- [X] T006 [US1] In `backend/app/db/cxi.py` add:
  - `get_cxi_engine(role: str, database: str) -> Engine`: read the setting, turn it into an address with
    `make_url`, set the database, and call `create_engine` with the three options. The address must use
    `mssql+pymssql` and have a login, a password and a host without `@`. Otherwise, or when `make_url` fails, raise
    `CxiConnectionError("<NAME> is not a usable connection address.")` using `from None` (FR-009, FR-010).
  - The dataclass `DatabaseCheck`, and `check_cxi_databases(role: str) -> list[DatabaseCheck]`: for each database,
    connect, run `SELECT 1`, and dispose of the engine. Any error while connecting gives `answered=False`, and
    the next database is still checked (FR-007). The error's text is not kept or logged (research.md Decision 5).
  Add no rule about regions, tables or rows: the login decides (FR-012).
  **Check**: T005 passes.
- [X] T007 [US1] Create `backend/scripts/check_cxi.py`, with a header comment as in `make_token.py`, and
  `backend/tests/test_check_cxi.py`. `main(arguments: list[str]) -> int` takes one role and follows the table in
  contracts/cxi-connection.md. It reads no token and starts no app.
  - Tests, with `check_cxi_databases` replaced: both answered gives the two lines and exit code 0. One failed gives
    its line, the other result, the hint and exit code 1 (FR-007).
  **Check**: `uv run python -m scripts.check_cxi --help` works, and `uv run pytest` passes.

**Checkpoint**: the check works for `admin` and `user`.

---

## Phase 4: User Story 2 - A new role needs only a login and a setting (P2)

**Goal**: a role the code has never named works after adding its setting.

**Independent Test**: `uv run pytest tests/test_cxi_connection.py -k new_role`

- [X] T008 [US2] In `backend/tests/test_cxi_connection.py` (FR-001, SC-007):
  - `test_new_role_uses_its_own_setting`: with only `MONITOR_DB_URL` set, `monitor` uses that login.
  - `test_new_role_without_setting_names_it`: the message is `MONITOR_DB_URL is not set.`
  - `test_new_role_with_digits_and_underscore`: `branch_2` uses `BRANCH_2_DB_URL`.
  - `test_new_role_is_not_named_in_the_code`: the text of `cxi.py` without its comments does not hold
    `"admin"`, `"user"` or `"monitor"`.
  **Check**: all pass with no change to `cxi.py`.

---

## Phase 5: User Story 3 - A role without a connection gets none (P3)

**Goal**: a refused role never reaches a server and never uses another login.

**Independent Test**: `uv run pytest tests/test_cxi_connection.py -k refused`

- [X] T009 [US3] In `backend/tests/test_cxi_connection.py`, with both settings filled in and the fake engine
  recording every call (FR-003, FR-004, SC-003):
  - `test_refused_badly_written_role`, with `The role name is not valid.`: an empty role, `Admin`, `admin ` with a space, `admin` with a line
    break after it, `2admin`, `_admin` and `ad-min`.
  - `test_refused_role_without_setting`, with the setting's name: `customer`.
  - `test_refused_empty_setting_uses_no_other_login`: `user` when `USER_DB_URL` is empty.
  - In every case `create_engine` was never called.
  **Check**: all pass. The line break case fails if the pattern is checked with `match` and `$` in place of
  `fullmatch`.

---

## Phase 6: User Story 4 - A database problem is easy to find and gives nothing away (P4)

**Goal**: the message names the database or the setting, and nothing else.

**Independent Test**: `uv run pytest tests/test_cxi_connection.py tests/test_check_cxi.py -k leak`

- [X] T010 [US4] Prove that nothing leaks (FR-007, FR-009, FR-010, SC-004). Use markers for the server, login and
  password, and look for them in the output, the error, its cause and context when printed, and the logs:
  - `backend/tests/test_cxi_connection.py`, `test_no_leak_from_unusable_setting`: each refused by name: other text, a
    bad port, a missing login, password or host, another driver, and a password with an uncoded `@`. The bad port
    must hold a marker itself, for example `:14marker`, because Python's own error repeats the port.
  - `backend/tests/test_check_cxi.py`, `test_no_leak_from_failed_database`, through `main()` with a fake engine whose error text holds all the markers:
    only `CXI_PDM` fails, only `CXI_SEM` fails, and both fail. The other database is still checked each time.
  - `test_no_leak_from_refused_role`, in the same file: a missing setting and a badly written role give their fixed message and exit code 1, with no traceback.
  **Check**: `uv run pytest` passes.
- [X] T011 [US4] Prove that the app does not depend on CXI (FR-013, FR-016), in
  `backend/tests/test_cxi_connection.py`: with no CXI setting, and `create_engine` in `cxi.py` replaced by one that
  fails the test if it is called, `/healthz` and `/readyz` and the chat route answer as today.
  **Check**: the test passes, and `git diff --stat` shows no change to `main.py`, `Settings`, the routes or the
  graph.

**Checkpoint**: all four stories work.

---

## Phase 7: Polish

- [X] T012 [P] Update `README.md`: the two CXI settings, their form, the codes for special
  characters (an uncoded `%` can change the password without an error), the check command, and the steps to add a
  role.
  **Check**: the text matches contracts/cxi-connection.md and holds no real login or password.
- [X] T013 Prove the tests catch broken checks. In a scratch copy, one change at a time: leave out the encryption,
  leave out the protocol version, fall back to `ADMIN_DB_URL`, change the role to small letters first, stop after the first failed database, print
  the driver's error, and drop `from None`.
  **Check**: each change makes at least one test fail. The project's own files are untouched.
- [X] T014 Run the whole suite, then walk through every step of `specs/018-role-connection/quickstart.md` and
  record what was seen. The developer fills in the two settings first. Step 8 needs Docker. A step that could not be
  run is reported and not counted as done.
  **Check**: `uv run pytest` passes, each step matches its expected result (SC-001, SC-002), and both parts of step 7,
  the stopped and the silent server, end within 10 seconds (FR-008, SC-005).
  **Seen on 2026-12-30**: all eight steps match. `admin` and `user` opened both databases, and so did `monitor` with
  only a setting. `user` read the estate data and was refused the transaction data (SQL error 229). The stopped
  server took 9.0 seconds in all. The settings were first written in the .NET form, which was refused by name with
  no value shown.
- [X] T015 Update `docs/roadmap.md` (row 4c to done) and rewrite `docs/status.md`, keeping it under one page: what 4c
  added, the new test count, any step not done, the certificate limit, and feature 5a as the next step with its
  open question about where a new role is given its tools and data.
  **Check**: both files agree, and `status.md` still lists the other open questions.

---

## Dependencies & Execution Order

- **Setup** (T001, T002), then **Foundational** (T003, T004), then the stories.
- **US1**: T005, then T006, then T007.
- **US2, US3 and US4** need US1. They change the same test files, so they run in order: T008, T009, T010, T011.
- **Polish**: T012 at any time after US1, then T013, T014 and T015 in order.

### Parallel Opportunities

T012 can run beside T008 to T011, because it changes only the README. The rest share files or depend on each
other.

```text
Task: "Update README.md"
Task: "T008 New role tests in backend/tests/test_cxi_connection.py"
```

## Implementation Strategy

1. **MVP**: phases 1 to 3. The check works for `admin` and `user`.
2. Add US2, US3 and US4. They are mostly tests, because the safe behaviour is built in from phase 2.
3. Polish, then stop for review before any commit.
