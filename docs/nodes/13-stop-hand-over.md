# Feature 13: Stop and hand over

**Node:** Stop and hand over

## Purpose
The safe ending when 3 replans failed or the budget ran out. The user hears what happened, and a person gets everything needed to continue.

## Rules
* STOP-1: The user gets a message from a fixed template: what was done, what was not done, and what happens next.
* STOP-2: The run is marked `handed_over`.
* STOP-3: Staff can read the full trace of a run: the plan, every replan, every tool call and result, and the audit entries. It is built from existing tables.
* STOP-4: The trace never shows secrets.

## Endpoint
`GET /api/v1/runs/{id}/trace` (staff role only)

## Example message
"I checked INV-1043 but could not confirm a duplicate charge. A billing agent will contact you today."

## Tests
Three failed replans end here, the budget ending ends here, the trace holds all steps, and a customer cannot read a trace.
