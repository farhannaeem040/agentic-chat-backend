# Feature Specification: Layer rules and test commands

**Feature Branch**: `012-feature-layer-rules`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Feature 1e, Layer rules and test commands (docs/nodes/01-project-base.md, slice 1e, BASE-7 and BASE-8). Keep it as small as possible. Two things only: (1) a layer rule test that reads the Python files under backend/app and fails, naming the file and the forbidden import, when a layer imports something it should not, plus a self-test proving the checker works on a fake bad file; (2) one documented command that runs every test offline, with no database and no model needed."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Catch a forbidden import automatically (Priority: P1)

Someone maintaining this backend wants a test that fails the moment a file in one layer
imports something that layer is not allowed to import, so an architecture drift is caught the
same day it is introduced, instead of being discovered much later during a manual review.

**Why this priority**: This is the core deliverable of this slice (BASE-7). It directly protects
the layering rule that every other feature in this project is built on top of
(`api` → `services` → `agent` → `tools`/`policy`/`safety`/`llm`, with only `db` touching the
database).

**Independent Test**: Can be fully tested by adding a deliberately forbidden import to any file
under `backend/app/` and confirming the test suite fails, naming that exact file and import;
removing the forbidden import makes that failure go away.

**Acceptance Scenarios**:

1. **Given** the current codebase, **When** the layer-rule test runs, **Then** it reports every
   file under `backend/app/` that imports something its layer is not allowed to import, naming
   the file and the forbidden import for each one found.
2. **Given** a small throwaway Python file placed in a temporary folder with a forbidden import
   written into it on purpose, **When** the checker's own self-test runs, **Then** it detects and
   reports that planted violation — proving the checker's logic works, not just that today's real
   code happens to be clean.
3. **Given** a file that only imports modules its own layer is allowed to import, **When** the
   layer-rule test runs, **Then** that file is never reported as a violation.

---

### User Story 2 - Run every test with one documented command (Priority: P2)

Someone running this project's tests wants one documented command that runs the entire test
suite, so they can confirm their change works without starting a database or configuring a real
model provider first.

**Why this priority**: This is the second deliverable of this slice (BASE-8). It is lower
priority than the check itself, but this slice is not done without it.

**Independent Test**: Can be fully tested by reading `CLAUDE.md` or `README.md`, running the
documented command on a machine with no database running and no model provider configured, and
confirming every test still executes (each one passing or failing on its own merits, never
erroring out for missing infrastructure).

**Acceptance Scenarios**:

1. **Given** a machine with no PostgreSQL running and no model provider configured, **When** the
   documented command is run from the `backend` folder, **Then** the whole test suite executes
   without any test erroring out for a missing database connection or a missing model.
2. **Given** a developer opening either `CLAUDE.md` or `README.md`, **When** they look for how to
   run the tests, **Then** they find the exact command written there.

---

### Edge Cases

- A file importing another file inside its own layer (for example, one `app/api/` file importing
  another `app/api/` file) is never a violation — the rule only restricts imports that cross into
  a different layer.
- `backend/app/main.py` is the app's composition root. It is expected to import from `app/api/`
  and `app/core/` to assemble the running app, so it is exempt from the layer rule rather than
  reported as a violation.
- `app/tools/`, `app/policy/`, `app/safety/` and `app/llm/` do not exist in the codebase yet. The
  rule for them is encoded now so it takes effect automatically the first time a later feature
  creates one of those folders.
- `app/core/` (settings, logging) is shared infrastructure that every layer above is allowed to
  import; this feature does not add any restriction on what `app/core/` itself may import.
- The codebase already contains one file that breaks the rule as stated: `app/api/ready.py`
  (added in an earlier feature, before this rule existed) imports directly from `app/db/`. This
  feature does not change `ready.py` to fix that. See **Open Items** below.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST contain exactly one new, offline, automated test file that scans
  every `.py` file under `backend/app/` and checks each file's import statements against the
  layer rules in FR-002.
- **FR-002**: The test MUST enforce these rules, taken from `CLAUDE.md`:
  - a. A file under `app/api/` may import from `app/services/` and `app/core/` (and any
    third-party package), but not from `app/agent/`, `app/db/`, `app/tools/`, `app/policy/`,
    `app/safety/`, or `app/llm/`.
  - b. A file under `app/services/` may import from `app/agent/` and `app/core/` (and any
    third-party package), but not from `app/db/`, `app/api/`, `app/tools/`, `app/policy/`,
    `app/safety/`, or `app/llm/`.
  - c. A file under `app/agent/` (including `app/agent/nodes/`) may import from `app/tools/`,
    `app/policy/`, `app/safety/`, `app/llm/`, and `app/core/` (and any third-party package), but
    not from `app/db/`, `app/api/`, or `app/services/`.
  - d. Only a file under `app/db/` may import something from `app/db/`. No file outside
    `app/db/` may import anything from it.
- **FR-003**: `backend/app/main.py` is exempt from FR-002: it is the app's composition root and
  is expected to import from `app/api/` and `app/core/` to wire the app together.
- **FR-004**: An import that stays inside one layer (for example, one `app/api/` file importing
  another `app/api/` file) is never reported as a violation.
- **FR-005**: When the test finds one or more forbidden imports, it MUST fail, and for every
  violation found its failure message MUST name both the offending file's path and the forbidden
  import statement.
- **FR-006**: The test suite MUST include a dedicated test that proves the checker's own logic is
  correct: it writes a small throwaway Python file containing a forbidden import into a temporary
  folder (outside `backend/app/`), runs the same checking logic against that folder, and asserts
  the planted violation is detected and reported.
- **FR-007**: The layer-rule test MUST run fully offline: no live database connection and no
  model/LLM call, consistent with every other test in this project.
- **FR-008**: This feature MUST NOT change any file under `backend/app/` to fix a layer-rule
  violation that the new test finds. If the checker finds the codebase already breaks a rule,
  that finding is recorded as a known, documented open item (see Open Items) instead of being
  silently fixed or silently excluded from the scan.
- **FR-009**: The project MUST document, in both `CLAUDE.md` and `README.md`, the exact single
  command that runs the project's entire automated test suite, offline, with no database and no
  model required.
- **FR-010**: The command documented per FR-009 MUST already be correct for the project's full
  current test suite — the one command a developer runs to execute every offline test in the
  project, not only the new layer-rule test.

## Open Items

- **OPEN-1**: `backend/app/api/ready.py` imports `backend/app/db/check.py` directly (added in an
  earlier feature, before this layer rule existed). Under FR-002d this is a forbidden import.
  Per FR-008, this feature does not change `ready.py` to fix it. The new layer-rule test will
  report this violation the first time it runs. How to carry this forward — fix `ready.py` in a
  later feature, or record a short, explicit, documented exception so the full suite keeps
  passing in the meantime — is a decision for `/speckit-plan`, not this spec, since changing app
  code is out of scope here.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Running the project's one documented test command, on a machine with no database
  running and no model provider configured, executes the entire test suite — every existing test
  plus the new layer-rule test — without any test erroring out for missing infrastructure.
- **SC-002**: Adding a new forbidden cross-layer import anywhere under `backend/app/` makes the
  very next test run fail, and the failure message identifies the exact file and import, without
  needing to read any code to find it.
- **SC-003**: The checker's self-test demonstrates that a known-bad import on a throwaway file is
  caught, independent of whatever state `backend/app/` happens to be in at the time.
- **SC-004**: A developer who has never seen this project can find the single offline test
  command in under 30 seconds by opening either `CLAUDE.md` or `README.md`.

## Assumptions

- `app/tools/`, `app/policy/`, `app/safety/` and `app/llm/` do not exist yet in this codebase
  (per `docs/nodes/01-project-base.md`); the rule for them is written now so it applies
  automatically once a later feature creates one of those folders.
- `app/core/` is shared infrastructure (settings, logging) that every layer in FR-002 is allowed
  to import; this feature places no restriction on what `app/core/` itself imports.
- The exact mechanism for carrying forward the one known existing violation (OPEN-1) — fixing it
  now versus recording a documented, narrow exception — is a planning-time decision, not a
  spec-level one, since this spec's scope excludes changing application code.
- No new third-party package is needed: the checker only needs to read Python source files as
  plain text or with Python's own `ast` module, both already available.
