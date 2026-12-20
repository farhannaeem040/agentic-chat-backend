# 0004: A denied step never replans

**Decision:** If the user has no right to a step, the step stops. It is logged and the user gets a plain message. The Planner is not asked for a new plan.

**Why:** A new plan cannot create a missing right. Retrying with different wording is also a way to probe for gaps.

**What it means:** The model is told only that the step was denied. The user message must not reveal whether the record exists.
