# Roadmap

One row is one Spec Kit feature. Rows 1a to 1e (with their sub rows) are tiny on purpose, so you can understand the base one small piece at a time. Do them in this order. Each feature replaces one or two empty nodes in the graph, so the app runs after every feature.

A feature is done when its check passes, not when code exists.

Spec Kit numbers its folders in the order they are created (`specs/001-...`, `specs/002-...`). Those numbers will not match the first column after 1e. Use the feature name to find the right row. The numbers in the `nodes/` file names do not match either: from the context builder on, a file name is one lower than its feature (`04-context-builder.md` is feature 5). Use the Node file column. `17-query-data.md` covers the CXI databases and belongs to 4c, 5d, 9a and 10a.

Status values: not started, in progress, done.

| # | Feature | Nodes | Node file | Done when | Status |
| --- | --- | --- | --- | --- | --- |
| 1a | Run a web app | none yet | `nodes/01-project-base.md` | You run one command and the browser shows `{"status": "ok"}` at `/healthz`. One test passes. | done |
| 1b | Config and logging | none yet | `nodes/01-project-base.md` | Settings come from environment variables and a local `.env`. A missing setting stops the app and names it. No message text in INFO logs. | done |
| 1b2 | JSON logs and request id | none yet | `nodes/01-project-base.md` | Logs are JSON. Every response has an `X-Request-ID` and the same id is in the log line. | done |
| 1b3 | Daily log file | none yet | `nodes/01-project-base.md` | Every log line is also written to `logs/app-YYYY-MM-DD.log`. A new file starts each day. Log files are not in git. | done |
| 1c1 | Postgres in Docker | none yet | `nodes/01-project-base.md` | `docker compose up -d` starts PostgreSQL only. You can connect to it. The app still runs with `uv run`. | done |
| 1c2 | Connect and readyz | none yet | `nodes/01-project-base.md` | The app connects to PostgreSQL. `GET /readyz` is ok, and fails when the database is stopped. | done |
| 1c3 | Migrations and first tables | none yet | `nodes/01-project-base.md` | One Alembic command creates `threads`, `messages` and `runs`. | done |
| 1c4 | App in Docker | none yet | `nodes/01-project-base.md` | `docker compose up --build` starts the app and PostgreSQL together. | done |
| 1d1 | State and one node | Reply to user (empty) | `nodes/01-project-base.md` | One dataclass holds the state. A graph with one node runs and returns the fixed answer `Not built yet`. Test only, no route. | done |
| 1d2 | All empty nodes | the 11 main path nodes, empty | `nodes/01-project-base.md` | The graph has the 11 main path nodes in a straight line, with the names from the picture. Each returns the state unchanged. The run still ends with the fixed answer. Branch nodes come with their own features. | done |
| 1d3 | Chat route | none new | `nodes/01-project-base.md` | `POST /api/v1/chat` with the refund message returns `{"reply": "Not built yet"}` through a service and the whole graph. | done |
| 1e | Layer rules and test commands | none yet | `nodes/01-project-base.md` | A test fails if a layer imports what it should not. One command runs all tests offline. | done |
| 2a | Read a token | Gateway | `nodes/02-gateway.md` | A valid token gives user id `cus_8812` and role `customer`. A missing, expired or wrongly signed token is refused by a plain function. | done |
| 2b | Protect the chat route | Gateway | `nodes/02-gateway.md` | The chat route needs a valid token. A bad or missing token gets 401 with a plain message. The user id comes only from the token. | done |
| 2c | Rate limit | Gateway | `nodes/02-gateway.md` | The 21st request in a minute from one user gets 429 with a retry time. The daily budget (GW-4) waits for feature 16. | done |
| 3 | Block prompt injection | Check input | `nodes/03-check-input.md` | Deferred on 2026-12-23. The Check input node stays an empty pass through. Come back to it later (regex rules, then a model check after feature 6). | deferred |
| 4a | Read name, role and language | Gateway | `nodes/02-gateway.md` | A valid token gives user id, name, role and language. A token without `name` gets 401. A missing `language` becomes `en`. The state holds `user_name`, `role` and `language`. | done |
| 4b | Sign tokens with RS256 | Gateway | `nodes/02-gateway.md` | Tokens are signed with a private key and checked with a public key. In `local` and `test` a key pair is made at startup. In `prod` the app refuses to start without `JWT_PUBLIC_KEY`. | done |
| 4b2 | New example in the code | none new | `nodes/02-gateway.md` | Code comments, tests and `make_token.py` use the decline rate example (`usr_1001`, role `admin`). No behavior changes and all tests pass. | not started |
| 4c | Connection per role and database check | Run tool | `nodes/17-query-data.md` | The role from the verified token picks its setting (`admin` uses `ADMIN_DB_URL`). The app connects to both `CXI_PDM` and `CXI_SEM` with that read only login and runs `SELECT 1` in each. An unknown role gets no connection. A database that cannot be reached gives a plain error that names the database and never shows the connection string. Needs the read only SQL Server login created first (run once in SSMS). | not started |
| 5a | Role and fixed context | Context builder | `nodes/04-context-builder.md` | For `usr_1001` with role `admin` the context holds the system prompt and only the tool `query_data`. An unknown role gets no tools. No database yet. | not started |
| 5b | Threads and saved messages | Context builder | `nodes/04-context-builder.md` | A chat creates a thread, saves the user message and the reply, and returns the thread id. Another user's thread id is refused. | not started |
| 5c | History in the context | Context builder | `nodes/04-context-builder.md` | The context holds the last 10 messages of this user's thread. Too long a history drops the oldest first. | not started |
| 5d | Data description | Context builder | `nodes/17-query-data.md` | The context describes only the data this role may read, and gives the last loaded dates. Needs the decision on how the data for the chat is built. | not started |
| 6 | Model gateway | Model gateway, LLM | `nodes/05-model-gateway.md` | The fake provider returns scripted text. Changing `LLM_PROVIDER` switches the provider with no code change. A failing model falls back to the second one. | not started |
| 7 | Planner | Planner, Check plan | `nodes/06-planner.md` | The decline rate question gives a saved 2 step plan. A plan with a disallowed tool is rejected and sent back once. | not started |
| 8 | Executor | Executor | `nodes/07-executor.md` | The plan runs one step at a time with a fake tool. Each step status is saved. | not started |
| 9a | SQL check | Check permission | `nodes/17-query-data.md` | A plain function accepts the example query and refuses anything that writes, holds two statements, or reads data the role may not see. | not started |
| 9b | Permission and Denied | Check permission, Denied, Say no and log it | `nodes/08-permission-denied.md` | `usr_1001` may run the example query. `usr_2002` is denied: stop, audit entry, plain message, model told only "denied". | not started |
| 10a | Run the query | Run tool | `nodes/09-tools.md` | `query_data` returns the rows for the example query. A slow query times out. Too many rows are cut, and the result says so. | not started |
| 10b | Check tool result | Check tool result | `nodes/09-tools.md` | A hidden instruction in a result is removed and logged. | not started |
| 11 | Compare to plan | Compare to plan | `nodes/10-compare-to-plan.md` | The planned call and the real call are both logged. A mismatch goes to the failure path. | not started |
| 12 | Approval and write once | Human approval, Recheck then write once | `nodes/11-approval-write-once.md` | Deferred on 2026-12-30. Every tool only reads, so there is nothing to approve. Come back to it with the first write tool. | deferred |
| 13 | Failures and replan | Sort the failure, Replan | `nodes/12-failures-replan.md` | A timeout retries twice. A broken query is corrected at most twice. A wrong approach replans at most 3 times. A missing detail asks the user. | not started |
| 14 | Stop and hand over | Stop and hand over | `nodes/13-stop-hand-over.md` | After 3 failed replans the user gets a clear summary and a human gets the full trace. | not started |
| 15a | Check output | Check output | `nodes/14-output-reply.md` | A figure in the text that is not in the query results is blocked. The reply names the period it used. | not started |
| 15b | Chart and table | Reply to user | `nodes/14-output-reply.md` | The decline rate question returns text, a bar chart and a table. The numbers in the chart come from the rows. A chart with an unknown column is dropped and the table is still sent. | not started |
| 15c | Streaming | Reply to user | `nodes/14-output-reply.md` | Data answers are sent whole. Normal chat streams in chunks. The user can cancel. | not started |
| 16a | Tracing, audit and cost | Tracing, audit log, cost tracking, golden set | `nodes/15-tracing-audit-cost.md` | One trace per request. Every denial is in the audit log. Cost per request is stored. A thumbs down saves the case to the golden set. | not started |
| 16b | Accuracy set | golden set | `nodes/15-tracing-audit-cost.md` | A command asks a real model the questions with known answers and prints which figures are right. It is run by hand, not in the offline tests. | not started |
| 17 | Search and memory | Search index, Ingestion, History, memory, files | `nodes/16-search-memory.md` | Later. Planned once features 1 to 16 are done. | not started |

## Database tables, and when each arrives

* Feature 1: `threads`, `messages`, `runs`
* Feature 7: `plans`, `plan_steps`
* Feature 9b: `audit_log`
* Feature 10a: `tool_calls`
* Feature 12 (deferred): `approvals`
* Feature 16a: `usage_events`, `golden_cases`
