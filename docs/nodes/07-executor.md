# Feature 8: Executor

**Node:** Executor (blue)

## Purpose
Runs the plan one step at a time and moves the loop forward. It does not decide permissions or sort failures. Other nodes do that.

## Input and output
* In: the plan, the current step, results so far
* Out: a tool call (name and arguments) or text for a `none` step, and an updated step status

## Rules
* EXE-1: One step at a time, in order.
* EXE-2: For a tool step, ask the model (through the Model gateway) to fill in the arguments as JSON. The arguments are checked against the tool's schema. The model's output is untrusted.
* EXE-3: For a `none` step, the model writes the text for that step only.
* EXE-4: A step status is saved after every change: `pending`, `running`, `done`, `failed`, `denied`, `waiting_approval`.
* EXE-5: A run stops after a maximum number of steps (a setting), as a guard against loops.
* EXE-6: Until feature 10, the tool step calls a fake tool.

## Prompt example
```text
You are an executor. Do only the step below. Return JSON only: {"tool": ..., "args": {...}}.

Step: s1, Get payment attempts for INV-1043
Tool to use: get_payment_attempts (args: invoice_id)
Customer: cus_8812
Results so far: none
```

Expected answer: `{"tool": "get_payment_attempts", "args": {"invoice_id": "INV-1043"}}`

## Tests
Steps run in order. Arguments that fail the schema become a failure. The loop guard stops a run that never ends.
