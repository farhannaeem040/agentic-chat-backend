# Feature Specification: All empty nodes

**Feature Branch**: `010-all-empty-nodes`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Feature 1d2, All empty nodes, from docs/nodes/01-project-base.md (BASE-4, second step of slice 1d). Add only this on top of 1d1: the graph gains all eleven main-path steps, in the exact order from the project's own picture; every step except the last is empty and passes a turn through unchanged; the last step keeps doing what it already does; each empty step lives in its own file, naming which later feature will fill it in."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See the whole main path take shape, in the right order (Priority: P1)

A developer needs to confirm that the agent's entire main path — every box the project's own picture shows, from the first check to the final reply — now exists as a real, ordered sequence of steps, even though most of them don't do anything yet. This proves the skeleton described by the picture can actually be built, in the exact order drawn.

**Why this priority**: This is the whole point of this feature: once the full shape exists, every later feature just replaces one step with real behavior instead of having to build new structure first.

**Independent Test**: List the full process's steps and confirm there are exactly eleven, in exactly the documented order, from the first check through to the final reply.

**Acceptance Scenarios**:

1. **Given** the process has been assembled, **When** a developer lists its steps, **Then** there are exactly eleven, with no step missing, no step repeated, and no extra step added.
2. **Given** that same list, **When** a developer checks the order, **Then** it exactly matches the documented order, starting with the first check and ending with the final reply.

---

### User Story 2 - Confirm nothing that already worked has broken (Priority: P2)

A developer needs to be sure that adding ten new, empty steps in front of the one step that already works (from the previous feature) hasn't changed the one thing that already worked: running a request still ends with the same fixed placeholder reply, and the request's own message is still exactly what was sent in.

**Why this priority**: Without this, there is no way to tell whether the ten new, "do-nothing" steps are actually doing nothing, or quietly breaking the one step that already worked.

**Independent Test**: Run the full process on a request that only has a message set, and confirm the result still has the same fixed placeholder reply, the same unchanged message, and every other value still at its starting point — exactly as it did before this feature.

**Acceptance Scenarios**:

1. **Given** a request with only a message set, **When** a developer runs the full process on it, **Then** the result's final reply is the same fixed placeholder text as before this feature.
2. **Given** that same run, **When** a developer looks at the result's message, **Then** it is exactly what was sent in, unchanged.
3. **Given** that same run, **When** a developer looks at every other value on the result, **Then** each one is still at the starting point it would have been at before any step ran.

---

### User Story 3 - Prove each new step truly does nothing on its own (Priority: P3)

A developer needs to verify, step by step, that each of the ten newly added steps genuinely changes nothing about a request handed to it alone — not just that the full chain happens to come out right, but that each individual step is confirmed harmless.

**Why this priority**: This gives confidence in each piece individually, which matters most once a later feature starts replacing one step at a time — a problem found here is isolated to one step, not hidden inside the whole chain.

**Independent Test**: Call each of the ten new steps on its own, by itself, with a request that has a message set, and confirm each one hands back nothing to change.

**Acceptance Scenarios**:

1. **Given** any one of the ten newly added steps, **When** a developer calls it alone with a request that has a message set, **Then** it reports no change to make to that request.

---

### Edge Cases

- What happens to the checks already in place from the previous feature (the single-step version)? They must keep passing exactly as written — this feature extends the process in front of the step they test, it does not replace or remove that step or its own checks.
- What happens if two of the eleven steps ended up with the same name by mistake? The ordered list from User Story 1 would show a wrong total or a name appearing twice instead of eleven distinct names in order, catching the mistake immediately.
- What happens once a later feature gives one of the ten empty steps real behavior? Not a concern for this feature — each empty step only needs to pass a request through unchanged for now; what happens when one gains real logic is that later feature's responsibility.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST provide eleven named processing steps, added in this exact order: a check on the incoming message, building context, planning, checking the plan, running the plan, checking permission, running a tool, checking a tool's result, comparing the result to the plan, checking the output, and replying to the user — matching the project's own picture of the main path.
- **FR-002**: Running the full process MUST visit all eleven steps in that exact order, start to finish, with no branch, condition or loop added by this feature.
- **FR-003**: Every step except the last (replying to the user) MUST be empty: each MUST pass every value of the request through completely unchanged.
- **FR-004**: The last step MUST keep doing exactly what it already does (from the previous feature): set the final reply to the fixed text "Not built yet", leaving every other value unchanged.
- **FR-005**: Running the full process on a request that only has a message set MUST produce the same result it did before this feature: the same fixed placeholder reply, the original message unchanged, and every other value still at its starting point.
- **FR-006**: Each of the ten new, empty steps MUST live in its own small, separate place, so each one can later be replaced with real behavior without touching any of the others.
- **FR-007**: Each of the ten new, empty steps MUST say, in a note at the very top of where it lives, which later piece of planned work is expected to replace it with real behavior.
- **FR-008**: This feature MUST NOT add any branch, condition, loop, API route, service, call to a model, tool, database access, or any of the project's separately planned branch steps (being denied, logging a denial, getting human approval, re-checking before a write, sorting out a failure, replanning, or stopping and handing over).
- **FR-009**: This feature MUST NOT add any new package dependency.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The full main path can be listed, in order, and matches the documented eleven names and order every time, checked automatically rather than by manual inspection.
- **SC-002**: Running the full process on a request with only a message set returns the same fixed placeholder reply and unchanged message every time, exactly as it did before this feature.
- **SC-003**: Each of the ten new steps, tested entirely on its own, changes nothing about a request it's given, every time.
- **SC-004**: A developer picking up any one of the ten still-empty steps can tell which later piece of work is expected to fill it in, without consulting any other document.

## Assumptions

- The eleven names and their order are taken directly from the task's origin node (BASE-4) and the
  project's own overview picture, and are treated as settled, not an open choice — the same
  treatment earlier features gave their own exactly-named pieces (for example, the three table names
  in feature 1c3).
- Which later feature is expected to fill in each of the ten empty steps follows the project's own
  existing feature list (for example, the incoming-message check belongs to a later feature about
  checking input, planning and plan-checking belong to a later feature about the planner, and so
  on); this spec does not reproduce that whole mapping — each empty step's own note names its own
  feature once written, per FR-007.
- The gateway, the model gateway and the model itself are explicitly not steps in this chain, per
  the task's origin node — they sit around the process, not inside it, and nothing in this feature
  touches them.
- "Empty" and "passes a request through unchanged" both mean a step hands back nothing to change —
  every value the request already held when that step received it is still exactly the same once
  the step is done.
