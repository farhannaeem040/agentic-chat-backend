# Overview: the picture of everything

The app answers questions about ATMs from the CXI databases, with text, charts and tables. The model writes the SQL, our code checks it, and it runs with a read only login (decision 0008).

One request goes from the top to the bottom of this picture. Read the picture first, then the notes under it.

* Orange boxes are safety checks. They are plain code, no model.
* Blue boxes are the orchestrator's own control. They decide what happens next.
* Gray boxes are everything else.

![Overview](overview.png)

## How to read it

1. The request is checked, then the Context builder collects what the model needs.
2. The Planner writes a plan for every request. A simple question gets a one step plan.
3. The Executor runs the plan one step at a time. Every step passes a permission check first.
4. A step that changes data waits for a person to approve it, then runs once. Today every tool only reads, so this path is not used yet.
5. If a step fails, it is sorted: retry, stop, ask the user, or replan (at most 3 times).
6. A step the user has no right to do is denied. It stops and is never replanned.
7. The final answer is checked, then sent. History is saved after the reply.

## Not drawn in the picture

These are part of the design but have no arrow on the board:

1. **Check input can block.** If it finds prompt injection, the request stops and the user gets a plain message. Nothing goes to the Planner.
2. **Check plan can reject.** A rejected plan goes back to the Planner with the reason added to the prompt.
3. **Sort the failure has four exits.** Timeout: retry the same step by going back to the Executor. Denied: go to the Denied box. Missing detail: ask the user. Wrong approach: replan. The failure table on the board lists these, but only Replan has an arrow.
4. **Compare to plan can fail.** If the real call differs from the planned call, the step goes to Sort the failure.
5. **Three endings go to Reply.** The Denied path (Say no and log it), Ask the user, and Stop and hand over all end in the Reply to user box, even though no arrows are drawn.
6. **Human approval pauses the request.** The pending approval is saved in our own tables, so it survives a restart. When a person approves, the run continues from the saved state.
7. **Reads and writes of history.** History, memory and files are read by the Context builder and saved to after the reply.

8. **The CXI databases.** Run tool reads them. They are SQL Server, read only, and separate from our own PostgreSQL tables.
9. **The SQL check.** It is part of Check permission: one statement, only reading, and only the data this role may see. See `nodes/17-query-data.md`.
10. **Charts and tables.** Reply to user sends the text, and a chart and table when they help. The front end draws the chart.

## Where to go next

* The order of work: `roadmap.md`
* What each node does: the files in `nodes/`
* Why the design is this way: the files in `decisions/`
* The example used everywhere: `examples/decline_rate_by_region.md`
