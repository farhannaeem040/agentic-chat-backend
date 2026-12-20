# 0002: No separate intent step

**Decision:** There is no intent router. Check input only masks card data and blocks prompt injection.

**Why:** The Planner already works out the goal, so a separate intent step does the same job twice and adds a model call.

**What it means:** The Context builder shows every tool the user's role may use, and searches documents with the message text. If we have many tools later, we can add a step that filters tools, not one that names goals.
