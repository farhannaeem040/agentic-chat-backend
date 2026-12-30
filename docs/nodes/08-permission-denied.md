# Feature 9: Permission and Denied

**Nodes:** Check permission (orange), Denied (blue), Say no and log it

## Purpose
Before every tool step, check that this user may do this operation. If not, stop cleanly.

## Input and output
* In: `user_id` and role (from the token), the tool name, the arguments
* Out: allowed, or denied

## Rules
* PERM-1: Every tool step is checked before it runs. No exceptions.
* PERM-2: The user id comes from the token in the state, never from the model.
* PERM-3: The check is plain code. The tool must be allowed for the role, and for `query_data` the SQL check must pass (SQL-7 to SQL-10 in `17-query-data.md`).
* PERM-4: Denied stops the step. The run never replans because of a denial.
* PERM-5: An entry is written to `audit_log`: time, user, tool, arguments, result `denied`, reason.
* PERM-6: The model is told only: "Step s1 was denied. Do not try another way to get the same data."
* PERM-7: The user gets "I can't do that with your account." It never names tables or says whether the record exists.
* PERM-8: Later, a denial that a person could approve (for example a very large export) can create an approval task instead.

## Example
* Allowed: `usr_1001`, role `admin`, reads decline rates.
* Denied: `usr_2002`, role `user`, may read only the ATM estate data and asks for decline rates.

## Tests
Allowed read, denied read, audit entry written, model message exact, user message exact, no replan after a denial, and a request where the model tries to put another user id in the arguments.

## Slices
* 9a: The SQL check, as one plain function with no graph. SQL-7 to SQL-10.
* 9b: The Check permission node, Denied, and the audit entry. PERM-1 to PERM-7.

## Test that assumes the model is fooled (from the feature 3 decision)
* A fake model provider returns a query for transaction data while the caller is logged in as `usr_2002`, whose role may read only the ATM estate data. A second case returns a `DELETE`. The test passes only if the code refuses it anyway: Check permission denies, an audit entry is written, and the model is told only "denied". This proves the protection does not depend on the planner or on any input filter.
