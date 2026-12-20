# Feature 12: Failures and replan

**Nodes:** Sort the failure (blue), Replan (blue)

## Purpose
Decide the right reaction to a failed step, in code. Replan only when the approach was wrong.

## The failure table
* Timeout: retry the same step.
* Denied: stop (feature 8). Never replan.
* Missing detail: ask the user.
* Wrong approach: replan.

## Rules
* FAIL-1: The failure type is decided by code (the kind of error), not by the model.
* FAIL-2: A timeout retries the same step up to 2 times, then counts as a wrong approach.
* FAIL-3: A missing detail ends the turn with a question to the user. The run waits for the next message.
* REP-1: The replan count is stored on the run. At most 3 replans.
* REP-2: The Planner prompt for a replan includes the failed plan and the failure.
* REP-3: Steps that are already done keep their results. Do not run them again.
* REP-4: A run also has a budget (steps, seconds, tokens). When it is used up, go to Stop and hand over.

## Prompt example for a replan
```text
You are a planner. Your last plan failed. Write a new plan as JSON only. Do not repeat the failed approach.

Failed plan: s1 get_payment_attempts, s2 propose_refund, s3 reply
Failure: s1 returned only one payment for INV-1043, so there is no duplicate to refund.
Replan number: 1 of 3
Allowed tools: get_payment_attempts, propose_refund
Message: I was charged twice for invoice INV-1043, please refund the extra payment.
```

## Tests
Each failure type goes to the right exit, a timeout retries twice, replan stops at 3, done steps are not repeated.
