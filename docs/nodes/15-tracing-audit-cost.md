# Feature 16: Tracing, audit log and cost tracking

**Nodes:** the cross cutting bar at the bottom of the picture

## Purpose
See what happened, prove who did what, and control cost. Also turn bad answers into tests.

## Rules
* TRC-1: Every request has one trace id (the request id). The saved plans, steps and tool calls form the trace, including the plan against the real calls and the replan count.
* AUD-1: `audit_log` covers every denial, approval, rejection and write: time, who, what, result.
* COST-1: Every model call is stored in `usage_events`: user, run, model, tokens, estimated cost.
* COST-2: The daily token budget per user is checked at the Gateway (this completes GW-4).
* GOLD-1: `POST /api/v1/feedback` with a thumbs down saves the full trace as a case in `golden_cases`.
* GOLD-2: A command replays the golden cases and prints which pass and which fail. It works with the `fake` provider.
* GOLD-3: The accuracy set holds real questions with known answers, for example the four figures checked in `docs/cxi/data-dictionary.md` (680,599 attempts in July 2026). It is run by hand with a real model and the real database, because it measures if the SQL is right. It is not part of `uv run pytest`.

## Slices
* 16a: Tracing, audit, cost and golden cases. All rules except GOLD-3.
* 16b: Accuracy set. GOLD-3.

## Tests
A trace for the example run, an audit entry for a denial, cost stored per call, a request over budget is refused at the Gateway, a thumbs down creates a case, the replay command runs offline.
