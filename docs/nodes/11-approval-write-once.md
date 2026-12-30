# Feature 12: Approval and write once (DEFERRED)

**Status:** Deferred on 2026-12-30. Every tool now only reads, so there is nothing to approve (decision 0008). The refund examples below are from the earlier design. Rewrite them when the first write tool is planned.

**Nodes:** Human approval (orange), Recheck then write once (orange)

## Purpose
A step that changes data waits for a person to approve it, checks the facts again, then runs exactly once.

## The approvals table
`id`, `run_id`, `step_id`, `user_id`, `tool`, `arguments`, `idempotency_key`, `status` (`pending`, `approved`, `rejected`, `expired`), `created_at`, `deadline_at`

## Rules
* APR-1: A write step stops before running. Its status becomes `waiting_approval` and a row is added to `approvals`.
* APR-2: The user is told: "Your refund request is with our billing team. You will hear back within 24 hours."
* APR-3: Staff with the `billing` role can list pending approvals and approve or reject one. Other roles get `403`.
* APR-4: After 24 hours a pending approval is marked as escalated (a flag, and a log line for now).
* APR-5: The pending state lives in the table, so it survives a server restart. Approving loads the row and continues the run.
* WRITE-1: After approval, check the facts again. Example: `pay_2` must still be unrefunded. If not, stop and tell the user why.
* WRITE-2: The write uses an idempotency key, for example `refund:INV-1043:pay_2`. The key is unique in the database.
* WRITE-3: Sending the same approval twice writes once. The second call returns the first result.

## Endpoints
`GET /api/v1/approvals`, `POST /api/v1/approvals/{id}/approve`, `POST /api/v1/approvals/{id}/reject`

## Tests
Pause and resume after a restart, double approval, reject, changed facts, wrong role, escalation flag after the deadline.

## Test that assumes the model is fooled (from the feature 3 decision)
* A fake model provider returns a plan with a write step the user never asked for. The test passes only if the write waits for the user's approval and nothing is written without it.
