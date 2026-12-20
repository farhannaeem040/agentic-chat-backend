# Feature 10: Compare to plan

**Node:** Compare to plan (orange)

## Purpose
Show whether the model followed its own plan. The planned call and the real call are both logged.

## Rules
* CMP-1: Compare the tool name and the key ids (for example `invoice_id`) of the real call with the planned step.
* CMP-2: Both are saved on the `tool_calls` row, with a `matched` flag.
* CMP-3: On a mismatch, the result is thrown away, not shown to the model, and the step goes to Sort the failure as a wrong approach.
* CMP-4: The share of runs where the plan was followed is available to tracing in feature 15.

## Example
Planned `get_payment_attempts(INV-1043)`, real call `get_payment_attempts(INV-1043)`: matched. If the real call were `propose_refund`, it is a mismatch.

## Open question for the owner
The picture draws this check after the tool has run. Doing it before the tool runs would stop a wrong call from happening at all. The permission check still protects every call either way. Decide when starting this feature.

## Tests
Match, tool mismatch, id mismatch, and both logged in each case.
