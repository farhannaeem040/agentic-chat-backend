# Feature 6: Planner and Check plan

**Nodes:** Planner (blue), Check plan (orange)

## Purpose
Every request gets a plan before anything runs. Check plan is plain code that rejects a bad plan.

## A plan step
`id`, `goal`, `tool` (a tool name or `none`), `is_write`

## Rules
* PLN-1: Every request gets a plan. A simple question gets a one step plan with tool `none`.
* PLN-2: The model answers with JSON only. It is parsed with Pydantic. Invalid JSON is retried once.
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

Allowed tools: get_payment_attempts, propose_refund
Customer: cus_8812
Message: I was charged twice for invoice INV-1043, please refund the extra payment.
```

Expected answer: the three step plan in `docs/examples/refund_dispute.md`.

## Tests
The refund plan, a one step plan for "how long will it take?", a plan with `run_sql` (rejected), invalid JSON (retried), a 9 step plan (rejected).
