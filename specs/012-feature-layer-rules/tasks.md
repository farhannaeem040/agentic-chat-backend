---

description: "Task list for feature 1e, Layer rules and test commands"
---

# Tasks: Layer rules and test commands

**Input**: Design documents from `/specs/012-feature-layer-rules/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, quickstart.md

**Tests**: Requested explicitly by the feature's own spec (FR-001, FR-006) — this entire feature
*is* a pair of tests, so every implementation task below is itself a test task.

**Organization**: Tasks are grouped by user story. There is no Setup or Foundational phase: no
new package, folder or shared scaffolding is needed before either story can start — each task
below creates or edits exactly one file, and the two stories touch entirely disjoint files
(`backend/tests/test_layer_rules.py` for US1; `CLAUDE.md`/`README.md` for US2), so they are
independent of each other from the first task.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 or US2)
- Every task names its exact file and its check.

---

## Phase 1: User Story 1 - Catch a forbidden import automatically (Priority: P1) 🎯 MVP

**Goal**: One new offline test file, `backend/tests/test_layer_rules.py`, that scans every `.py`
file under `backend/app/` and fails — naming the file and the forbidden import — when a layer
imports something CLAUDE.md's rules do not allow, plus a self-test proving the checker's own
logic works.

**Independent Test**: Run `uv run pytest backend/tests/test_layer_rules.py -v` from `backend/`.
Both tests pass. Then follow quickstart.md step 4 (temporarily add a forbidden import to
`app/api/health.py`) and confirm the real-scan test fails, naming that file and import; undo the
edit and confirm it passes again.

- [X] T001 [US1] In a new file `backend/tests/test_layer_rules.py`, write the rule tables and the
  scanning function, with a comment on every line that does something and an example value, per
  `data-model.md`:
  - `ALLOWED_TARGETS`, a plain `dict[str, list[str]]`: `{"api": ["services", "core"], "services":
    ["agent", "core"], "agent": ["tools", "policy", "safety", "llm", "core"]}` (data-model.md's
    table, verbatim from CLAUDE.md).
  - `DB_LAYER_NAME = "db"`, the one protected layer (FR-002d).
  - `KNOWN_EXCEPTIONS`, a plain `list` of `(importer_path, imported_module)` tuples, with exactly
    one entry today: `("api/ready.py", "app.db.check")`, and a comment above it naming OPEN-1 in
    `specs/012-feature-layer-rules/spec.md` and explaining it predates this rule (feature 1c2, no
    app code change here — per research.md Decision 4).
  - A function, e.g. `layer_of(file_relpath: str) -> str | None`, that returns the first folder
    name of a path relative to the scanned root (e.g. `"api/chat.py"` → `"api"`;
    `"agent/nodes/check_input.py"` → `"agent"`), or `None` when the file sits directly in the
    root with no subfolder (e.g. `"main.py"`) — per research.md Decision 2. Use a plain `for` loop
    over `pathlib.Path(file_relpath).parts`-style logic or an equivalent explicit `if`/`else`
    chain; no comprehension, no walrus operator.
  - **Windows note**: wherever a file's path relative to the scanned root is turned into the
    `file_relpath` string used in `layer_of()`, in violation tuples, and in `KNOWN_EXCEPTIONS`
    (e.g. `"api/ready.py"`), build it with `pathlib.Path(...).as_posix()`, never plain `str(...)`.
    On this project's Windows host, `str(Path.relative_to(root))` yields backslashes (e.g.
    `"api\\ready.py"`), which would never equal the forward-slash strings used throughout this
    file, silently breaking the `KNOWN_EXCEPTIONS` match and the self-test's assertion.
    `as_posix()` always returns forward slashes, on Windows and Linux alike.
  - A function, e.g. `imports_in_file(file_path: str) -> list[str]`, that reads the file's text
    with `pathlib.Path(file_path).read_text()`, parses it with `ast.parse()`, and walks it with a
    plain `for node in ast.walk(tree):` loop, checking `isinstance(node, ast.Import)` and
    `isinstance(node, ast.ImportFrom)` explicitly (research.md Decision 1), collecting each
    imported module's full dotted path as a string (e.g. `"app.db.check"`, `"fastapi"`).
  - A function, e.g. `find_layer_violations(root_dir: str, package_prefix: str) ->
    list[tuple[str, str]]`, that: walks every `*.py` file under `root_dir` with
    `pathlib.Path(root_dir).rglob("*.py")`; for each file, builds its `file_relpath` with
    `file_path.relative_to(root_dir).as_posix()` (forward slashes on every platform, per the
    Windows note above); works out its layer with `layer_of()`
    and skips it entirely (no layer, e.g. `main.py`) when `layer_of()` returns `None`; for each of
    that file's imports from `imports_in_file()`, skips it when it does not start with
    `package_prefix + "."` (e.g. skips `"fastapi"`, keeps `"app.db.check"`); otherwise resolves
    the import's own target layer (the dotted segment right after the prefix, e.g. `"db"` from
    `"app.db.check"`); then applies, in order: (a) if the importer's own layer is
    `DB_LAYER_NAME`, always allow; (b) else if the target layer is `DB_LAYER_NAME`, record a
    violation (FR-002d); (c) else if the importer's own layer is not a key of
    `ALLOWED_TARGETS`, allow (e.g. `core` has no restriction); (d) else if the target layer
    equals the importer's own layer, allow (FR-004, same-layer import); (e) else if the target
    layer is in `ALLOWED_TARGETS[importer_layer]`, allow; (f) else record a violation, as a
    `(file_relpath, imported_module)` tuple.
  - **Check**: `uv run python -c "from tests.test_layer_rules import find_layer_violations;
    print(find_layer_violations('app', 'app'))"` run from `backend/` (adjust the import path to
    however the file ends up structured) prints a list containing exactly one tuple,
    `('api/ready.py', 'app.db.check')` — the one known, pre-existing violation — and nothing else.

- [X] T002 [US1] In `backend/tests/test_layer_rules.py`, write
  `test_backend_app_follows_layer_rules`: call `find_layer_violations("../app", "app")` (or the
  correct relative/absolute path to `backend/app` from the test file — use a path built from
  `__file__`, not a hardcoded machine-specific absolute path), then assert that every violation
  returned is present in `KNOWN_EXCEPTIONS`, and `pytest.fail()` with a message that names the
  file and the forbidden import (FR-005) for any violation that is not. Comment the assertion
  with an example of what a real failure message would read, e.g. `"app/api/health.py imports
  forbidden module app.agent.graph"`.
  **Check**: `uv run pytest backend/tests/test_layer_rules.py::test_backend_app_follows_layer_rules -v`
  from `backend/` passes.

- [X] T003 [US1] In `backend/tests/test_layer_rules.py`, write the self-test required by FR-006,
  e.g. `test_checker_detects_a_planted_bad_import`: use `tempfile.mkdtemp()` to create a fresh
  temp folder; inside it, create a subfolder named `api` and write one small fake `.py` file into
  it (e.g. `bad.py`) whose only content is a forbidden import written on purpose, e.g. `"from
  app.agent.graph import build_graph\n"` (comment: this mirrors a real `api → agent` violation
  under FR-002a); call `find_layer_violations(temp_dir, "app")` against that temp folder; assert
  the returned list contains exactly one tuple naming `"api/bad.py"` and `"app.agent.graph"`; then
  clean up the temp folder (e.g. `shutil.rmtree(temp_dir)`).
  **Check**: `uv run pytest backend/tests/test_layer_rules.py::test_checker_detects_a_planted_bad_import -v`
  from `backend/` passes.

- [X] T004 [US1] Confirm both tests together, and confirm the checker's failure path for real (not
  just the self-test): run `uv run pytest backend/tests/test_layer_rules.py -v` from `backend/` —
  both tests pass. Then, temporarily, add one line `from app.agent.graph import build_graph` to
  the top of `backend/app/api/health.py`, re-run the same command, and confirm
  `test_backend_app_follows_layer_rules` now fails with a message naming `api/health.py` (or its
  full path, however T002 wrote it) and `app.agent.graph`. Remove the added line from
  `backend/app/api/health.py` afterward and re-run once more to confirm it passes again — leave
  `health.py` exactly as it was before this task.
  **Check**: the three runs above behave exactly as described; `backend/app/api/health.py` is
  unchanged from before this task once it is done.

**Checkpoint**: User Story 1 is fully functional and independently testable — the layer-rule
check exists, fails loudly on a real new violation, and its own logic is proven correct by the
self-test, independent of today's state of `backend/app/`.

---

## Phase 2: User Story 2 - Run every test with one documented command (Priority: P2)

**Goal**: `CLAUDE.md` and `README.md` both name the one command, `uv run pytest` (run from
`backend/`), that runs the project's entire offline test suite — no database, no model.

**Independent Test**: With no PostgreSQL running and no model provider configured, open
`CLAUDE.md` and `README.md`, find the documented command in each, run it from `backend/`, and
confirm the whole suite executes without any test erroring out for missing infrastructure.

- [X] T005 [P] [US2] In `CLAUDE.md`, add one short line documenting the offline test command —
  for example, in the "How we work" section or its own short line near it — stating plainly:
  running `uv run pytest` from the `backend` folder runs the project's entire test suite,
  offline, with no database and no model required (FR-009, FR-010).
  **Check**: `CLAUDE.md` contains the literal text `uv run pytest` next to a sentence saying it
  runs every test offline.

- [X] T006 [P] [US2] In `README.md`: confirm the existing "Run the tests" section (already reads
  `uv run pytest`, from the `backend` folder) is unchanged and correct; then, in the "Coming in
  later features" list near the bottom, remove the now-stale bullet `"Feature 1e: one command runs
  every test offline."` — that command now exists and is documented above, so it no longer
  belongs in a "coming later" list. Leave the "Feature 1d" bullet in that same list exactly as the
  prior feature wrote it, this task does not revisit it.
  **Check**: `README.md`'s "Run the tests" section still reads `uv run pytest`; the "Coming in
  later features" list no longer mentions feature 1e.

**Checkpoint**: Both user stories are independently functional — anyone reading either doc file
alone finds the one correct offline test command.

---

## Phase 3: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the whole feature together and close out the slice's own documentation.

- [X] T007 Run the project's full offline test suite once more: `uv run pytest` from `backend/`.
  Report the total pass count. Confirm the count is the same as before this feature plus the two
  new tests from T002/T003 (no existing test's behavior changed).
  **Check**: `uv run pytest` reports all tests passing, with exactly two more tests than the
  count reported at the end of feature 1d3.

- [X] T008 Walk through `specs/012-feature-layer-rules/quickstart.md` by hand, steps 1 through 5,
  and report what was seen for each step (quote the actual command output, not just "it worked").
  **Check**: all five quickstart steps behave exactly as quickstart.md describes.

- [X] T009 [P] Update `docs/status.md`: add one new bullet under "Where we are" for "Feature 1e,
  Layer rules and test commands, is done, closing slice 1e," describing
  `backend/tests/test_layer_rules.py` (the rule table, the self-test, and the one documented,
  commented `KNOWN_EXCEPTIONS` entry for `api/ready.py` → `app.db.check`, with OPEN-1's resolution
  stated plainly), and the `CLAUDE.md`/`README.md` documentation edits. Change the "Next step"
  line to `"1. Start feature 2 (Gateway) with /speckit-specify."` (per `docs/roadmap.md`'s next
  row after 1e).
  **Check**: `docs/status.md`'s "Where we are" list has a new 1e bullet; its "Next step" line
  names feature 2, Gateway.

- [X] T010 [P] Update `docs/roadmap.md`: change the `1e` row's **Status** column from `not
  started` to `done`.
  **Check**: the `1e` row in `docs/roadmap.md`'s table reads `done` in its last column.

---

## Dependencies & Execution Order

### Phase Dependencies

- **User Story 1 (Phase 1)**: No dependencies — can start immediately.
- **User Story 2 (Phase 2)**: No dependencies — can start immediately, in parallel with Phase 1;
  it touches only `CLAUDE.md` and `README.md`, never `backend/app/` or `backend/tests/`.
- **Polish (Phase 3)**: Depends on both Phase 1 and Phase 2 being complete (T007 counts tests
  from Phase 1; T009 describes both phases' work).

### Within Each User Story

- T001 before T002 and T003 (both tests call the function T001 writes).
- T002 and T003 can be written in either order once T001 exists, but are listed sequentially here
  since they live in the same file.
- T004 after T002 and T003 (it exercises the finished file's failure path).
- T005 and T006 have no order dependency on each other or on anything in Phase 1.

### Parallel Opportunities

- T005 and T006 (Phase 2) can run in parallel with all of Phase 1 — different files entirely.
- T005 and T006 can also run in parallel with each other — `CLAUDE.md` vs. `README.md`.
- T009 and T010 can run in parallel with each other — different files — once T007 and T008 have
  produced the numbers/observations they describe.

---

## Parallel Example

```bash
# Once Phase 1 and Phase 2 are both done, in parallel:
Task: "Update docs/status.md with the 1e summary and next step"
Task: "Update docs/roadmap.md's 1e row to done"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (T001–T004): the layer-rule checker and its self-test exist and both pass.
2. **STOP and VALIDATE**: run `uv run pytest backend/tests/test_layer_rules.py -v` — both tests
   pass; the deliberate-break-it check in T004 behaves as expected.
3. This alone already satisfies BASE-7.

### Incremental Delivery

1. Phase 1 → BASE-7 satisfied, independently testable.
2. Phase 2 → BASE-8 satisfied, independently testable, no dependency on Phase 1.
3. Phase 3 → confirms the whole suite together and updates `docs/status.md` /
   `docs/roadmap.md` to close out slice 1e.

## Notes

- [P] tasks = different files, no dependencies.
- [Story] label maps each task to US1 or US2.
- No Setup or Foundational phase was generated: this feature adds no new package and no new
  folder, and both stories' first tasks have nothing to wait on.
- T004 is the one task in this feature that temporarily edits a file under `backend/app/`
  (`health.py`) — and only to prove the checker's failure path, reverting the edit within the
  same task, never leaving it changed. This does not conflict with FR-008 (no permanent change to
  `backend/app/` to fix a violation): nothing here is a violation being fixed, and nothing is left
  changed when the task ends.
