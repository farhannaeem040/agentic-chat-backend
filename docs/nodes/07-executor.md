# Feature 8: Executor

**Node:** Executor (blue)

## Purpose
Runs the plan one step at a time and moves the loop forward. It does not decide permissions or sort failures. Other nodes do that.

## Input and output
* In: the plan, the current step, results so far
* Out: a tool call (name and arguments) or text for a `none` step, and an updated step status

## Rules
* EXE-1: One step at a time, in order.
* EXE-2: For a tool step, ask the model (through the Model gateway) to fill in the arguments as JSON. The arguments are checked against the tool's schema. The model's output is untrusted.
* EXE-3: For a `none` step, the model writes the text for that step only. In the last step it may also choose a chart: a type and column names, never the numbers (REPLY-5).
* EXE-7: For `query_data`, the argument is the SQL. The prompt holds the data description from the context (CTX-7).
* EXE-4: A step status is saved after every change: `pending`, `running`, `done`, `failed`, `denied`, `waiting_approval`.
* EXE-5: A run stops after a maximum number of steps (a setting), as a guard against loops.
* EXE-6: Until feature 10, the tool step calls a fake tool.

## Prompt example
```text
You are an executor. Do only the step below. Return JSON only: {"tool": ..., "args": {...}}.

Step: s1, Get the decline rate of each region for July 2026
Tool to use: query_data (args: sql, one SELECT for SQL Server)
Data you may use: <the data description from the context>
Results so far: none
```

Expected answer: `{"tool": "query_data", "args": {"sql": "SELECT TOP (5) ..."}}`, with the query in `docs/examples/decline_rate_by_region.md`

## Tests
Steps run in order. Arguments that fail the schema become a failure. The loop guard stops a run that never ends.
