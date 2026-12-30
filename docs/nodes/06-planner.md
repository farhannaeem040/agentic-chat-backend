# Feature 7: Planner and Check plan

**Nodes:** Planner (blue), Check plan (orange)

## Purpose
Every request gets a plan before anything runs. Check plan is plain code that rejects a bad plan.

## A plan step
`id`, `goal`, `tool` (a tool name or `none`), `is_write`

## Rules
* PLN-1: Every request gets a plan. A simple question gets a one step plan with tool `none`.
* PLN-2: The model answers with JSON only. It is parsed with Pydantic. Invalid JSON is retried once.
* PLN-4: The plan says what data a step needs, in words. The SQL is written later, in the Executor.
* PLN-3: The plan is saved in `plans` and `plan_steps`, linked to the run.
* CPL-1: Every tool in the plan must be in this user's allowed list.
* CPL-2: A plan has at most 8 steps (a setting).
* CPL-3: Whether a step needs approval comes from the tool's definition, not from the model's `is_write`.
* CPL-4: A rejected plan goes back to the Planner once, with the reason in the prompt. A second rejection stops the run with a plain message.

## Prompt example
```text
You are a planner. Do not run anything. Write a short plan as JSON only.
Each step has: id, goal, tool (one of the allowed tools or "none"), is_write (true or false).
Use as few steps as possible. A simple question is one step with tool "none".

Allowed tools: query_data
User: usr_1001
Message: Which regions had the highest decline rate in July 2026? Show me a chart.
```

Expected answer: the two step plan in `docs/examples/decline_rate_by_region.md`.

## Tests
The decline rate plan, a one step plan for "what does decline rate mean?", a plan with `delete_data` (a tool that does not exist, rejected), invalid JSON (retried), a 9 step plan (rejected).
