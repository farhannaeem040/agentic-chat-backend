# Status

Rewritten at the end of every session. Keep it under one page. Link to the roadmap for progress, do not copy it here.

**Last updated:** 2026-12-30 (feature 4b)

## Where we are
* Done: features 1a to 1e, 2a to 2c, 4a and 4b. Feature 3 is deferred. See `roadmap.md` for each one, and its folder in `specs/` for the details.
* `POST /api/v1/chat` needs a valid token, allows 20 requests a minute per user, and runs the whole graph. Ten of the 11 nodes are still empty, so every reply is `Not built yet`.
* The token's user id, name, role and language reach `AgentState`. No node reads them yet.
* The tables `threads`, `messages` and `runs` exist, but no code reads or writes rows yet.
* Tokens are signed with RS256. `prod` needs `JWT_PUBLIC_KEY`; `local` and `test` make a new key pair at every start (`app/gateway/keys.py`). `JWT_SECRET` is gone.
* All 140 tests pass offline (`uv run pytest` from `backend/`).

## Last session
* Built feature 4b. `backend/scripts/make_token.py` makes a test token for the app running with `APP_ENV=local`. The README shows how.
* A startup error about a missing setting used to show parts of the other settings' values. It no longer does.
* One new package: `cryptography`, through `pyjwt[crypto]`.
* Each bad token in the tests has exactly one fault. A new required claim must be added to all of them.

## Not checked yet
* 4b quickstart step 6: that a real Docker image builds with the new package and holds no `.local` folder. Docker was not running. A test does check that `.dockerignore` lists the folder.

## Known limits
* A local restart makes a new key pair, so earlier test tokens stop working.
* `api/ready.py` imports `db` directly. It is the one known exception in `test_layer_rules.py`, to be fixed in feature 5b.
* The rate limit is kept in memory, so it resets on a restart and is not shared between processes.
* When `localhost` resolves to both IPv6 and IPv4, `/readyz` can take about 4 seconds to report a stopped database. `POSTGRES_HOST=127.0.0.1` avoids it.

## Next step
1. Decide the SQL Server question below, then start feature 4c (Connection per role and database check) with `/speckit-specify`.

## Open questions
* Feature 4c connects to SQL Server (`CXI_PDM`, `CXI_SEM`), but the constitution names only PostgreSQL and `nodes/04-context-builder.md` does not describe 4c. Decide before 4c.
* Compare to plan: should it run before the tool runs (stops a wrong call) or after (as the picture
  draws it)? See `nodes/10-compare-to-plan.md`. Decide before feature 11.
* Feature 3 (Check input) is deferred; the node is an empty pass through. The whiteboard still shows it as a working check. Mark it deferred on the board.
* Rotate the exposed key in the other repo (`agentic-chat-app`, committed `.mcp.json`).
