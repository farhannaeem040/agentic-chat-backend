# Feature 15: Tracing, audit log and cost tracking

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

## Tests
A trace for the refund run, audit entries for a denial and an approval, cost stored per call, a request over budget is refused at the Gateway, a thumbs down creates a case, the replay command runs offline.
