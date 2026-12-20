# 0005: State lives in our tables, no LangGraph checkpointer

**Decision:** Conversation, plan, step and approval state are stored in our own PostgreSQL tables. The graph is rebuilt from them on every turn.

**Why:** One copy of the state keeps restarts, approvals, debugging and deletion consistent. A human approval can wait up to 24 hours, so it must survive a restart.

**What it means:** A pending approval is a row in the `approvals` table with the plan, the step number, the idempotency key and the deadline. When a person approves, the run loads that row and continues.
