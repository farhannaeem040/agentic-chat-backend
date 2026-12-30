# Status

Rewritten at the end of every session. Keep it under one page. Link to the roadmap for progress, do not copy it here.

**Last updated:** 2026-12-30 (feature 4c done)

## Where we are
* The app is now a data assistant for ATMs: it answers from the CXI databases with text, charts and tables. The model writes the SQL and code checks it. See decision 0008. Feature 4c is the first code for it.
* Done: features 1a to 1e, 2a to 2c, and 4a to 4c. Feature 3 is deferred. See `roadmap.md` for each one, and its folder in `specs/` for the details.
* `POST /api/v1/chat` needs a valid token, allows 20 requests a minute per user, and runs the whole graph. Ten of the 11 nodes are still empty, so every reply is `Not built yet`.
* The token's user id, name, role and language reach `AgentState`. No node reads them yet.
* The tables `threads`, `messages` and `runs` exist, but no code reads or writes rows yet.
* Tokens are signed with RS256. `prod` needs `JWT_PUBLIC_KEY`; `local` and `test` make a new key pair at every start (`app/gateway/keys.py`). `JWT_SECRET` is gone.
* `app/db/cxi.py` turns a role into its read only connection to CXI, and `uv run python -m scripts.check_cxi admin` tests it. No node uses it yet.
* All 177 tests pass offline (`uv run pytest` from `backend/`).

## Last session
* Changed the design documents to fit decision 0008: constitution 1.2.0, overview, roadmap, node files, a new `nodes/17-query-data.md`, and a new example instead of the refund. Feature 12 is deferred.
* The source documents from CXI are in `cxi/`.
* Compared the CXI documents with the real databases. They match. What the chat must allow for is in `data/cxi-findings.md`. The most important: the 2026 transactions look generated.
* Added the 17 missing views to `cxi/view-definitions.sql`, and put real region names in the example.
* Decided: each role has its own read only login, and the login decides what the role sees. Roles are not a fixed list: the role name gives the setting name, for example `monitor` uses `MONITOR_DB_URL`. Two test logins exist on the developer's computer, `cxi_test_admin` and `cxi_test_user`.
* Built feature 4c, `specs/018-role-connection/`, and checked it against the real databases: `user` reads the estate data and SQL Server refuses it the transactions. The driver is `pymssql`, the only one of three that ran in our Docker image unchanged.
* Feature 4b (RS256 tokens) was finished just before this. Each bad token in the tests has exactly one fault, and a new required claim must be added to all of them.

## Known limits
* A local restart makes a new key pair, so earlier test tokens stop working.
* `api/ready.py` imports `db` directly. It is the one known exception in `test_layer_rules.py`, to be fixed in feature 5b.
* The CXI connection is encrypted, but the driver does not check the server's certificate. Solve this before `prod` uses a server across an untrusted network.
* The rate limit is kept in memory, so it resets on a restart and is not shared between processes.
* When `localhost` resolves to both IPv6 and IPv4, `/readyz` can take about 4 seconds to report a stopped database. `POSTGRES_HOST=127.0.0.1` avoids it.

## Next step
1. Decide where a new role is given its tools and data (below), then feature 5a (Role and fixed context).
* Older code and tests still use the refund example. Change them when a feature edits those files. `make_token.py` still makes role `customer` by default, so use `--role admin` from 4c on.

## Open questions
* How is the data for the chat built: existing `CXI_SEM` views, new views, or something else? Decide before 5d.
* Where is a new role given its tools and data? Connecting needs no code change (4c), but TOOL-5 says the tool registry lists roles, and SQL-4 keeps a list of objects per role. Best kept in one place. Decide before 5a.
* What may the role `user` read in the end? For now only the ATM estate data. Decide before 5d.
* Are the 2026 transactions generated test data? Ask the CXI team. If so, comparing 2026 with 2025 is not meaningful.
* May CXI rows be sent to an outside model provider? Decide before feature 6 uses a real one.
* Does this chat replace "Ask Your Data" and "AI Assistant" in the CXI application, or sit beside them? Decide before 15b, because it decides who draws the charts.
* Is the GitHub repository private? `cxi/` stays out of git until this is confirmed.
* Compare to plan: should it run before the tool runs (stops a wrong call) or after (as the picture
  draws it)? See `nodes/10-compare-to-plan.md`. Decide before feature 11.
* Feature 3 (Check input) is deferred; the node is an empty pass through. The whiteboard still shows it as a working check. Mark it deferred on the board.
* Rotate the exposed key in the other repo (`agentic-chat-app`, committed `.mcp.json`).
