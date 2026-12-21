# Research: Layer rules and test commands

## Decision 1: Parse imports with Python's `ast` module, not text/regex matching

**Decision**: Read each file's source with `pathlib.Path.read_text()`, parse it with
`ast.parse()`, and walk the tree with a plain `for` loop over `ast.walk(tree)`, checking
`isinstance(node, ast.Import)` and `isinstance(node, ast.ImportFrom)` explicitly.

**Rationale**: A plain substring search (e.g. checking whether the literal text `"app.agent"`
appears anywhere in a file) was tried once already in this project, in feature 1d3's
`test_route_file_does_not_import_agent`, and it produced a false positive: an explanatory code
comment that merely mentioned the string `"app.agent"` in prose tripped the check, even though no
real import existed. Using `ast` instead means only real `import`/`from ... import` statements
are ever inspected — comments and string literals can never trigger a false violation.

**Alternatives considered**:
- Regex/text search for `^import `/`^from ` lines — rejected for the false-positive risk above.
- Dynamically importing each module and inspecting `sys.modules` — rejected: it would require
  every referenced module to actually import successfully, including ones under `app/tools/`,
  `app/policy/`, `app/safety/` and `app/llm/` that do not exist yet (per
  `docs/nodes/01-project-base.md`), which is far heavier and more fragile than a static check
  needs to be.

## Decision 2: Classify each file's layer purely from its own folder path

**Decision**: A file's "layer" is the first folder name in its path relative to the scanned
root (`backend/app/`). For example, `api/chat.py` → layer `api`; `agent/nodes/check_input.py` →
layer `agent` (the `nodes` subfolder does not change the layer). A file that sits directly in the
scanned root, with no subfolder at all (today, only `main.py` and `__init__.py`), has no layer
and is exempt from the per-layer check entirely.

**Rationale**: This makes the rule self-maintaining. It automatically covers
`app/agent/nodes/*.py` under the `agent` rule (FR-002c) without a special case, and it will
automatically start covering `app/tools/`, `app/policy/`, `app/safety/` and `app/llm/` the
moment a later feature creates one of those folders — no change to this feature's code is
needed. Exempting root-level files by their *location* (not by hardcoding the name `main.py`)
also means the exemption keeps working even if the composition root is ever renamed.

**Alternatives considered**: A hand-maintained dictionary mapping each known file to its layer —
rejected as brittle; it would need a manual update every time a file is added, and would not
generalize to folders that do not exist yet.

## Decision 3: The "only `db` may import `db`" rule is a separate, blanket check

**Decision**: Check this rule independently of the three per-layer allow-lists: for every file
whose own layer is not `db` (including files whose layer is `core`, which has no entry in the
allow-list table at all), if any of its imports resolve to the `db` layer, that is a violation —
regardless of what the allow-list table says for that file's own layer.

**Rationale**: Unlike the other three rules in FR-002 (`api→services/core`,
`services→agent/core`, `agent→tools/policy/safety/llm/core`), nothing in CLAUDE.md's rule list
grants *any* layer permission to import `db`. It is phrased as its own restriction ("only `db/`
talks to the database"), not as one more "layer X may import layer Y" entry, so the checker
keeps it as its own explicit rule rather than forcing it into the same table.

**Alternatives considered**: Folding `db` into the allow-list table with an empty allowed-set for
every layer — rejected because it reads less clearly than the rule actually is: the real rule is
"nobody but `db` imports `db`," not "every layer's allow-list happens to exclude `db`."

## Decision 4: Carry forward the one known violation as a visible, commented exception

**Decision**: `app/api/ready.py` importing `app/db/check.py` directly (OPEN-1 in `spec.md`) is
recorded in the new test file as one entry in a short `KNOWN_EXCEPTIONS` list, each entry naming
the offending file's path and the forbidden import, with a comment pointing at
`specs/012-feature-layer-rules/spec.md`'s OPEN-1. The real-scan test treats any violation that
exactly matches an entry in that list as known and expected; any *other* violation still fails
the test normally, with the file and import named in the failure message (FR-005).

**Rationale**: FR-008 forbids both silently fixing the violation and silently excluding the file
from the scan. A visible, narrow, commented allow-list entry does neither: `ready.py` is still
scanned, the violation is still detected by the same logic that would catch any other violation,
and it is only filtered out of the failure *after* being found, with a comment anyone reading the
test file will see. This also keeps `uv run pytest` green, matching every prior feature's "Done
when: tests pass," rather than leaving the suite permanently red for a known, already-scoped
issue.

**Alternatives considered**:
- Leave the test failing until a later feature fixes `ready.py` — rejected: `spec.md`'s SC-001
  expects the whole suite to run cleanly end to end, and a permanently red test is a worse
  signal for everyone than one clearly commented exception.
- Fix `ready.py` now — rejected: explicitly out of scope per FR-008 and the user's own "do not
  change app code" instruction for this feature.

## Decision 5: The documented command is `uv run pytest`, run from `backend/`

**Decision**: Document, in both `CLAUDE.md` and `README.md`, that `uv run pytest` (run from the
`backend/` folder) is the one command that runs the project's entire offline test suite.

**Rationale**: This is already true today — every existing test in `backend/tests/` already runs
offline (the `fake` model provider and no live Postgres connection, per the constitution and the
project's existing fixtures) — it is simply not yet written down as the project's one official
test command in `CLAUDE.md`. `README.md` already has a "Run the tests" section with this exact
command; this feature's job on the README side is to confirm it stays accurate and to remove the
now-stale "Coming in later features → Feature 1e" bullet, since that command already exists.

**Alternatives considered**: A separate wrapper script (e.g. `backend/run_tests.sh` /
`.ps1`) — rejected: `uv run pytest` is already the one correct command; adding a wrapper would be
an unneeded layer for a command that already works, contrary to "as simple as possible."
