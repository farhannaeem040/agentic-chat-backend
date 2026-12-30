# Feature 13: Failures and replan

**Nodes:** Sort the failure (blue), Replan (blue)

## Purpose
Decide the right reaction to a failed step, in code. Replan only when the approach was wrong.

## The failure table
* Timeout: retry the same step.
* Denied: stop (feature 9). Never replan.
* Missing detail: ask the user.
* Broken query: correct the query in the same step.
* Wrong approach: replan.

## Rules
* FAIL-1: The failure type is decided by code (the kind of error), not by the model.
* FAIL-2: A timeout retries the same step up to 2 times, then counts as a wrong approach.
* FAIL-3: A missing detail ends the turn with a question to the user. The run waits for the next message.
* FAIL-4: A broken query (SQL-10, or an error from SQL Server about the query) goes back to the model with a short error, at most 2 times in one step. Then it counts as a wrong approach. A denied query is never sent back.
* FAIL-5: An empty result is not a failure. The reply says there is no data and gives the last loaded date.
* REP-1: The replan count is stored on the run. At most 3 replans.
* REP-2: The Planner prompt for a replan includes the failed plan and the failure.
* REP-3: Steps that are already done keep their results. Do not run them again.
* REP-4: A run also has a budget (steps, seconds, tokens). When it is used up, go to Stop and hand over.

## Prompt example for a replan
```text
You are a planner. Your last plan failed. Write a new plan as JSON only. Do not repeat the failed approach.

Failed plan: s1 query_data (decline rate by region), s2 reply
Failure: s1 timed out 3 times. The query read every transaction one by one.
Replan number: 1 of 3
Allowed tools: query_data
Message: Which regions had the highest decline rate in July 2026? Show me a chart.
```

## Tests
Each failure type goes to the right exit, a timeout retries twice, a broken query is corrected at most twice, an empty result is answered, replan stops at 3, done steps are not repeated.
