<!--
Sync Impact Report
Version change: unratified template to 1.0.0
Modified principles: none (initial adoption)
Added principles: 1. Spec First; 2. The Model Proposes, Code Decides; 3. Denied Stops, Writes Run Once;
  4. Tool Results Are Data; 5. State Lives In Our Tables; 6. Free, Repeatable Tests; 7. Private By Default;
  8. Simple And Readable; 9. Small Steps
Added sections: Technology, Governance
Removed sections: unused placeholder sections from the template (Section 2 Name, Section 3 Name) were not carried forward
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
verified login token.

### 3. Denied Stops, Writes Run Once
A step the user has no right to do is denied, logged, and never replanned. A write needs human
approval, a recheck, and runs once with an idempotency key.

### 4. Tool Results Are Data
Text from tools, documents and searches is never treated as instructions.

### 5. State Lives In Our Tables
Conversation, plan, step and approval state are stored in our PostgreSQL tables. No LangGraph
checkpointer.

### 6. Free, Repeatable Tests
The model provider is set by configuration. Tests use the fake provider, run offline and cost
nothing.

### 7. Private By Default
At INFO level and above, logs never contain message text, prompts or tool arguments. No secrets in
code or git.

### 8. Simple And Readable
Code is as simple as possible and readable by a C# developer. A comment goes on each line that does
something. Every API route starts with a header comment. Graph node files stay thin.

### 9. Small Steps
One feature at a time, each with its tests. The refund example in docs/examples must keep passing.
Update docs/status.md before a session ends.

## Technology

Python, FastAPI, LangGraph, SQLAlchemy with Alembic, PostgreSQL and Docker Compose, backend only.

## Governance

The constitution overrides other documents. A change needs a version bump and a note in
docs/decisions. Every plan includes a Constitution Check.

**Version**: 1.0.0 | **Ratified**: 2026-12-20 | **Last Amended**: 2026-12-20
