# Implementation Plan: Layer rules and test commands

**Branch**: `012-feature-layer-rules` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/012-feature-layer-rules/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add one new offline test file, `backend/tests/test_layer_rules.py`, that statically reads every
`.py` file under `backend/app/`, works out which layer (`api`, `services`, `agent`, `db`, `core`)
each file belongs to from its own folder path, and fails — naming the file and the forbidden
import — if a file imports something its layer is not allowed to import under the rules in
`CLAUDE.md`. The same file also contains a self-test that runs the identical checking logic
against a throwaway temp folder with a planted bad import, proving the checker's logic works on
its own. Separately, document the one existing command (`uv run pytest`, from `backend/`) that
already runs the whole suite offline, in both `CLAUDE.md` and `README.md`. No application code
under `backend/app/` is changed; the one pre-existing rule violation found while writing the spec
(`app/api/ready.py` → `app/db/check.py`) is carried forward as a short, visible, commented
exception inside the new test file, not silently fixed or silently excluded from the scan.

## Technical Context

**Language/Version**: Python 3.12 (`backend/pyproject.toml`'s `requires-python = ">=3.12"`), same
as every existing feature in this project.

**Primary Dependencies**: Python's own standard library only — `ast` (to parse each file's import
statements), `pathlib` (to walk `backend/app/` and build a temp folder for the self-test). No new
package is added; `pytest` (already a dev dependency) is the only test runner involved.

**Storage**: N/A — this feature reads source files from disk; it does not read or write anything
in PostgreSQL, and does not change how any existing code talks to the database.

**Testing**: `pytest`, run with `uv run pytest` from `backend/`, fully offline — no live database
connection, no model/LLM call. This feature's own new tests follow the same rule, and this
feature is also what formally documents that command as the project's one offline test command.

**Target Platform**: Same backend server process as every other feature (Windows dev machine or
Linux CI, FastAPI app under `uv`). This feature adds no new runtime surface — it only adds tests
and two documentation edits.

**Project Type**: Single backend project (existing structure under `backend/app/` and
`backend/tests/`) — no frontend, no new project.

**Performance Goals**: N/A. The checker reads roughly two dozen small Python files; runtime is
negligible next to the rest of the suite.

**Constraints**: Must not require a database connection or a model call (FR-007); must not add a
new package (user instruction); must not change any file under `backend/app/` to fix a layer
violation the checker finds (FR-008); must not touch `backend/.env` or print any of its values
(standing project rule); `uv run pytest` must keep passing (every prior feature's "Done when").

**Scale/Scope**: Scans the ~25 `.py` files currently under `backend/app/`; the rule table is
written generically by folder name so it keeps working once `app/tools/`, `app/policy/`,
`app/safety/` and `app/llm/` are created by later features, with no change to this feature's code.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|-----------|--------|-------|
| 1 | Spec First | PASS | Traces to `spec.md` FR-001…FR-010 and `docs/nodes/01-project-base.md` slice 1e (BASE-7, BASE-8). The one place code and the stated rule disagree (`ready.py`) is recorded as OPEN-1 and asked about, not silently invented around. |
| 2 | Model Proposes, Code Decides | N/A | No permissions, limits or model calls are touched by this feature. |
| 3 | Denied Stops, Writes Run Once | N/A | No writes or approvals are touched by this feature. |
| 4 | Tool Results Are Data | N/A | No tool calls are involved. |
| 5 | State Lives In Our Tables | N/A | No persisted state is added or changed; the checker only reads source files from disk. |
| 6 | Free, Repeatable Tests | PASS | Both new tests run fully offline (FR-007); no model provider is configured or needed. |
| 7 | Private By Default | PASS | The checker only reads import lines in source code — no message text, prompt, tool argument or secret is ever read, logged or printed. |
| 8 | Simple And Readable | PASS | The checker is one plain, commented, `ast`-based scan with explicit `for`/`if` statements — no comprehension, `lambda`, walrus operator, `zip()`-slice trick, multi-value `for`-unpacking or metaprogramming (see research.md Decision 1). |
| 9 | Small Steps | PASS | One bounded feature (1e) of `docs/roadmap.md`; `docs/status.md` is updated at the end, per the constitution and this project's established pattern. |

No violations to justify — **Complexity Tracking** section is omitted.

**Post-Phase-1 re-check**: After Phase 0 (research.md) and Phase 1 (data-model.md,
quickstart.md) were written, the table above still holds unchanged. Decision 4's resolution of
OPEN-1 (a visible, commented `KNOWN_EXCEPTIONS` entry rather than a silent fix) keeps Principle 1
(Spec First — nothing is invented or hidden) and Principle 8 (Simple And Readable — the exception
is as plain and visible as the rest of the checker) satisfied; no new gate failure was found.

## Project Structure

### Documentation (this feature)

```text
specs/012-feature-layer-rules/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

No `contracts/` folder: this feature exposes no API, CLI or other external interface — it is a
test and two documentation edits, internal to the backend's own codebase.

### Source Code (repository root)

```text
backend/
├── app/                         # UNCHANGED by this feature (read-only input to the checker)
│   ├── api/
│   ├── services/
│   ├── agent/
│   │   └── nodes/
│   ├── db/
│   ├── core/
│   └── main.py
└── tests/
    └── test_layer_rules.py      # NEW: the layer-rule checker + both its tests

CLAUDE.md                        # EDITED: add the one documented offline test command
README.md                        # EDITED: confirm/finish the "Run the tests" section and
                                  #   remove the now-stale "Feature 1e" bullet from
                                  #   "Coming in later features"
```

**Structure Decision**: Single existing backend project; no new folder. One new file,
`backend/tests/test_layer_rules.py`, holds the rule table, the scanning function, and both
required tests (FR-001 and FR-006) together, since FR-006's self-test must run "the same
checking logic" as the real scan — keeping both in one file is the simplest way to guarantee
that without importing test helpers across files. Two existing docs are edited in place.

## Complexity Tracking

> No Constitution Check violations — this section is not needed.
