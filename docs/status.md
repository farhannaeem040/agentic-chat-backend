# Status

Rewritten at the end of every session. Keep it under one page. Link to the roadmap for progress, do not copy it here.

**Last updated:** 2026-12-30 (design changed to ATM questions, model writes the SQL)

## Where we are
* The app is now a data assistant for ATMs: it answers from the CXI databases with text, charts and tables. The model writes the SQL and code checks it. See decision 0008. No app code has changed for this yet.
* Done: features 1a to 1e, 2a to 2c, 4a and 4b. Feature 3 is deferred. See `roadmap.md` for each one, and its folder in `specs/` for the details.
* `POST /api/v1/chat` needs a valid token, allows 20 requests a minute per user, and runs the whole graph. Ten of the 11 nodes are still empty, so every reply is `Not built yet`.
* The token's user id, name, role and language reach `AgentState`. No node reads them yet.
* The tables `threads`, `messages` and `runs` exist, but no code reads or writes rows yet.
* Tokens are signed with RS256. `prod` needs `JWT_PUBLIC_KEY`; `local` and `test` make a new key pair at every start (`app/gateway/keys.py`). `JWT_SECRET` is gone.
* All 140 tests pass offline (`uv run pytest` from `backend/`).

## Last session
* Changed the design documents to fit decision 0008: constitution 1.2.0, overview, roadmap, node files, a new `nodes/17-query-data.md`, and a new example instead of the refund. Feature 12 is deferred.
* The source documents from CXI are in `cxi/`.
* Feature 4b (RS256 tokens) was finished just before this. Each bad token in the tests has exactly one fault, and a new required claim must be added to all of them.

## Known limits
* A local restart makes a new key pair, so earlier test tokens stop working.
* `api/ready.py` imports `db` directly. It is the one known exception in `test_layer_rules.py`, to be fixed in feature 5b.
* The rate limit is kept in memory, so it resets on a restart and is not shared between processes.
* When `localhost` resolves to both IPv6 and IPv4, `/readyz` can take about 4 seconds to report a stopped database. `POSTGRES_HOST=127.0.0.1` avoids it.

## Next step
1. Decide the region question below, then feature 4c (Connection per role and database check).
* Older code and tests still use the refund example. Change them when a feature edits those files. `make_token.py` still makes role `customer` by default, so use `--role admin` from 4c on.

## Open questions
* Should a role also be limited to some regions? Decide before 4c.
* How is the data for the chat built: existing `CXI_SEM` views, new views, or something else? Decide before 5d.
* Which roles exist, and what may each one read? Decide before 5d.
* May CXI rows be sent to an outside model provider? Decide before feature 6 uses a real one.
* Does this chat replace "Ask Your Data" and "AI Assistant" in the CXI application, or sit beside them? Decide before 15b, because it decides who draws the charts.
* `cxi/view-definitions.sql` lacks 17 views that the data dictionary uses. Ask for them if the existing views are chosen.
* Compare to plan: should it run before the tool runs (stops a wrong call) or after (as the picture
  draws it)? See `nodes/10-compare-to-plan.md`. Decide before feature 11.
* Feature 3 (Check input) is deferred; the node is an empty pass through. The whiteboard still shows it as a working check. Mark it deferred on the board.
* Rotate the exposed key in the other repo (`agentic-chat-app`, committed `.mcp.json`).
