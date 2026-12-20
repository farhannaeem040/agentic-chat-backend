# 0001: Every request gets a plan

**Decision:** Every request goes through the Planner, even a simple follow up question. A simple question gets a one step plan.

**Why:** One path is easier to test and debug. The saved plan shows what the system meant to do, so we can check whether the model followed it. The cost is one extra small model call.

**What it means:** The Executor always has a plan to run. A shortcut for simple questions can be added later, but only with its own rule.
