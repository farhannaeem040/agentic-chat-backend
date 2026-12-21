# Data Model: Layer rules and test commands

This feature has no business data entities — it is a static check over source files. The
"model" below is the small set of internal structures the checker in
`backend/tests/test_layer_rules.py` uses; it exists so the plan and tasks can refer to these by
name precisely, not to describe anything persisted or returned by the app.

## `ALLOWED_TARGETS` (a plain `dict[str, list[str]]`)

The per-layer allow-list from FR-002a–c. Keys and values are layer names (folder names under
`backend/app/`), written out in full, verbatim from `CLAUDE.md`:

| Layer (key) | May import (value) |
|-------------|---------------------|
| `api` | `services`, `core` |
| `services` | `agent`, `core` |
| `agent` | `tools`, `policy`, `safety`, `llm`, `core` |

A layer not listed here as a key (`core`, `db`, and — once they exist — `tools`, `policy`,
`safety`, `llm`) has no per-layer restriction from this table; `db` is still covered separately,
below.

Importing *within* one's own layer (e.g. one `api` file importing another `api` file) is always
allowed and is not looked up in this table at all (FR-004).

## `DB_LAYER_NAME` (the string `"db"`)

A single constant naming the one protected layer (FR-002d). Any file whose own layer is not
`db` that imports something resolving to the `db` layer is a violation, independent of
`ALLOWED_TARGETS`.

## `KNOWN_EXCEPTIONS` (a plain `list` of `(importer_path, imported_module)` pairs)

The documented, visible carry-forward of OPEN-1 (research.md Decision 4):

| importer_path | imported_module |
|---------------|------------------|
| `api/ready.py` | `app.db.check` |

A violation is only ever filtered against this list after being found — it is never used to skip
scanning a file.

## `Violation` (one found rule break)

A small record the scanning function produces for each forbidden import it finds, carrying
exactly what FR-005 requires the failure message to name:

| Field | Example value | Used for |
|-------|----------------|----------|
| `file_path` | `"api/ready.py"` | names the offending file |
| `imported_module` | `"app.db.check"` | names the forbidden import |

`file_path` is always built with `Path.relative_to(root_dir).as_posix()`, never plain `str(...)`,
so it is always forward-slash — on this project's Windows host, plain `str()` would produce
backslashes (e.g. `"api\\ready.py"`), which would never match the forward-slash strings used in
`KNOWN_EXCEPTIONS` or in the self-test's assertion.

## Scanning root and package prefix (the two inputs every call needs)

The scanning function itself is generic (research.md Decision 2), so it always takes two plain
string inputs, never hardcoded:

| Input | Real-scan test's value | Self-test's value |
|-------|-------------------------|--------------------|
| `root_dir` | `backend/app` | a fresh `tempfile.mkdtemp()` folder |
| `package_prefix` | `"app"` | `"app"` (the planted fake file also uses `app.` imports, so one piece of logic covers both without a second code path) |
