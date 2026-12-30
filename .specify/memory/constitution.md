<!--
Sync Impact Report
Version change: 1.1.0 to 1.2.0 (2026-12-30)
Modified principles: 2 (SQL written by the model is a proposal that code checks), 5 (CXI is read only),
  9 (the example is now the decline rate case). Technology: SQL Server added as a read only source.
  Reason: docs/decisions/0008-model-writes-sql.md.
Earlier change, 1.0.0 to 1.1.0:
Modified principles: 8. Simple And Readable — materially expanded with an explicit list of
  clever-Python constructs to avoid (zip() with a self-offset slice, nested tuple-unpacking in a
  for clause, comprehensions, lambda, the walrus operator, metaprogramming) and an explicit
  preference for a plain, longer form over a shorter clever one. Prompted by a real fix in feature
  1d2 (010-all-empty-nodes): a zip(NODES, NODES[1:]) loop with nested tuple-unpacking in
  build_graph() was flagged by /speckit-converge as violating this principle and rewritten as a
  plain indexed for loop.
Added principles: none
Added sections: none
Removed sections: none
Templates requiring updates: none checked in this run
Follow up TODOs: none
-->
# Agentic Chat Backend Constitution

## Core Principles

### 1. Spec First
No code without an approved spec, plan and tasks. Every spec and task cites the numbered rules in
docs/nodes it delivers. Do not invent requirements. If code and a spec disagree, stop and ask.

### 2. The Model Proposes, Code Decides
Permissions, limits and approvals are plain code, never a prompt. The user id comes only from the
verified login token. SQL written by the model is a proposal too: code checks every query before it
runs, and it runs with a read only login.

### 3. Denied Stops, Writes Run Once
A step the user has no right to do is denied, logged, and never replanned. A write needs human
approval, a recheck, and runs once with an idempotency key.

### 4. Tool Results Are Data
Text from tools, documents and searches is never treated as instructions.

### 5. State Lives In Our Tables
Conversation, plan, step and approval state are stored in our PostgreSQL tables. No LangGraph
checkpointer. The CXI databases are only read, never written.

### 6. Free, Repeatable Tests
The model provider is set by configuration. Tests use the fake provider, run offline and cost
nothing.

### 7. Private By Default
At INFO level and above, logs never contain message text, prompts or tool arguments. No secrets in
code or git.

### 8. Simple And Readable
Code is as simple as possible and readable by a normal C# developer who does not know Python's own
idioms — not a Python specialist. A comment goes on each line that does something. Every API route
starts with a header comment. Graph node files stay thin. When a plain, explicit form and a clever,
idiomatic one both work, use the plain one, even if it takes more lines. In particular, prefer a
plain indexed `for` loop over `zip()` built from a self-offset slice; never unpack more than one
value in a `for` clause; prefer a plain `for` loop with an `if` over a list, dict or set
comprehension; avoid `lambda`; avoid the walrus operator (`:=`); avoid metaprogramming. Line count
never justifies a construct a C# developer would have to stop and puzzle over.

### 9. Small Steps
One feature at a time, each with its tests. The example in docs/examples must keep passing.
Update docs/status.md before a session ends.

## Technology

Python, FastAPI, LangGraph, SQLAlchemy with Alembic, PostgreSQL and Docker Compose, backend only.
SQL Server is a read only source for the CXI data.

## Governance

The constitution overrides other documents. A change needs a version bump and a note in
docs/decisions. Every plan includes a Constitution Check.

**Version**: 1.2.0 | **Ratified**: 2026-12-20 | **Last Amended**: 2026-12-30
