# Status

Rewritten at the end of every session. Keep it under one page. Link to the roadmap for progress, do not copy it here.

**Last updated:** 2026-12-30 (after feature 4a: token tests and docs corrected)

## Where we are
* Done: features 1a to 1e, 2a to 2c and 4a. Feature 3 is deferred. See `roadmap.md` for each one, and its folder in `specs/` for the details.
* `POST /api/v1/chat` needs a valid token, allows 20 requests a minute per user, and runs the whole graph. Ten of the 11 nodes are still empty, so every reply is `Not built yet`.
* The token's user id, name, role and language reach `AgentState`. No node reads them yet.
* The tables `threads`, `messages` and `runs` exist, but no code reads or writes rows yet.
* All 116 tests pass offline (`uv run pytest` from `backend/`).

## Last session
* The older bad token tests had no `name` claim, so since 4a they were refused for that and proved nothing else. Each bad token now has exactly one fault. A new required claim must be added to all of them.
* Feature numbers in `nodes/` and in the code comments now match the roadmap. The file names in `nodes/` did not change.
* The README and the outdated comments were corrected.

## Known limits
* `api/ready.py` imports `db` directly. It is the one known exception in `test_layer_rules.py`, to be fixed in feature 5b.
* The rate limit is kept in memory, so it resets on a restart and is not shared between processes.
* When `localhost` resolves to both IPv6 and IPv4, `/readyz` can take about 4 seconds to report a stopped database. `POSTGRES_HOST=127.0.0.1` avoids it.

## Next step
1. Start feature 4b (Sign tokens with RS256) with `/speckit-specify`.

## Open questions
* Feature 4c connects to SQL Server (`CXI_PDM`, `CXI_SEM`), but the constitution names only PostgreSQL and `nodes/04-context-builder.md` does not describe 4c. Decide before 4c.
* Compare to plan: should it run before the tool runs (stops a wrong call) or after (as the picture
  draws it)? See `nodes/10-compare-to-plan.md`. Decide before feature 11.
* Feature 3 (Check input) is deferred; the node is an empty pass through. The whiteboard still shows it as a working check. Mark it deferred on the board.
* Rotate the exposed key in the other repo (`agentic-chat-app`, committed `.mcp.json`).
