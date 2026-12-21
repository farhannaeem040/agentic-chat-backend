# Feature Specification: State and one node

**Feature Branch**: `009-state-and-one-node`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Feature 1d1, State and one node, from docs/nodes/01-project-base.md (BASE-5, first step of slice 1d). Add only this on top of 1c4: a single state holding one conversation turn's values, with plain defaults so it can be created empty; a graph with exactly one step that sets a fixed placeholder answer; a function that builds and runs that graph; the agent logic must not depend on the API or database layers."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a conversation turn with nothing but defaults (Priority: P1)

A developer building the next piece of the agent needs a single, well-defined place to hold everything about one conversation turn — who asked, what they said, what's been figured out so far, and how it's going. They need to be able to create a fresh one with no setup at all, so every later feature that builds on it starts from the same known, empty shape.

**Why this priority**: Nothing else in the agent can be built until there is one agreed shape for "everything about this turn." This is the foundation every later node and feature reads from and writes to.

**Independent Test**: Create a new turn's state with no values supplied and confirm all nine expected values are present, each holding its plain starting value, with status already "new".

**Acceptance Scenarios**:

1. **Given** no input at all, **When** a developer creates a new conversation turn's state, **Then** it is created successfully, with no error and no missing value.
2. **Given** a freshly created state, **When** a developer looks at its status, **Then** it reads "new".
3. **Given** a freshly created state, **When** a developer looks at any of its text, count or collection values, **Then** each holds a plain, empty-equivalent starting value (empty text, zero, or an empty collection, as fits that value).

---

### User Story 2 - Run the smallest possible version of the agent (Priority: P2)

A developer needs to prove, before any real decision-making logic exists, that a conversation turn's state can actually be carried through a running process and come out the other side with an answer — even if that answer is only a placeholder. This is the first time the pieces (a turn's state, a running process, a result) connect end to end.

**Why this priority**: This is the whole point of this feature's second half — proving the wiring works — but it depends on User Story 1's state already existing.

**Independent Test**: Build the process with its one step, run it on a turn that only has a message filled in, and confirm the result's answer is the fixed placeholder text and the original message is still there, unchanged.

**Acceptance Scenarios**:

1. **Given** a turn's state with only a message filled in, **When** a developer runs the one-step process on it, **Then** the result's answer reads "Not built yet".
2. **Given** that same run, **When** a developer looks at the result's message, **Then** it is exactly what was supplied, unchanged by the run.
3. **Given** the process that was built, **When** a developer counts its steps, **Then** there is exactly one.

---

### Edge Cases

- What happens if the one-step process is run on a turn with no message at all (every value left at its default)? The run still succeeds and still sets the fixed placeholder answer — this feature's one step does not look at the message's content at all.
- What happens if the same turn's state is run through the process more than once? Not defined by this feature — running the same turn repeatedly, or picking up where an earlier run left off, is a concern for later features once there is real decision-making to resume.
- What happens if agent logic from this feature is tempted to read a value directly from the API layer or the database layer? It must not — this feature's logic only ever receives and returns a turn's state as plain data; reaching into either of those layers is a defect, which a dedicated automated check added in a later feature (1e) is expected to catch for every feature from then on.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST provide a single representation of one conversation turn, holding exactly nine named values: who is asking, what they said, the context gathered for the turn, the plan chosen for it, which step of that plan is current, the results collected so far, how many times it has been replanned, its current status, and the final answer.
- **FR-002**: Creating a new turn's state with no values supplied MUST succeed, with every one of the nine values set to a plain, empty-equivalent starting value appropriate to that value (empty text for a text value, zero for a count, an empty collection for a list- or dictionary-shaped value).
- **FR-003**: A freshly created turn's status MUST start as "new".
- **FR-004**: The project MUST provide a runnable process with exactly one step, whose job is to produce the turn's final answer.
- **FR-005**: Running that process MUST set the final answer to the fixed text "Not built yet", and MUST leave every other value the caller supplied (for example, the message) unchanged.
- **FR-006**: The project MUST provide one function that builds this process, ready to run, with no route, service, or other caller-supplied wiring needed to use it.
- **FR-007**: The process MUST NOT resume a run from any save point of its own; carrying a turn's state across a restart is the project's own responsibility, to be added in a later feature, not this process's.
- **FR-008**: The agent logic added by this feature MUST NOT read from, or otherwise depend on, the project's API layer or its database layer — it must be usable and fully testable on its own, offline.
- **FR-009**: This feature MUST NOT add an API route, a service, a call to a model, a tool, any reading or writing of rows in the database, a second processing step, or any branching between steps.

### Key Entities

- **Turn state**: Everything known about one conversation turn while the agent is working on it. Holds who is asking, what they said, the context gathered for the turn, the plan chosen for it, which step of that plan is current, the results collected so far, how many times it has been replanned, its current status (starting as "new"), and its final answer (starting empty, until the process sets it).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can create a ready-to-use turn's state with a single call and no required inputs, succeeding every time.
- **SC-002**: Running the one-step process on a turn that only has a message set always returns the fixed placeholder answer, with the original message still present, every time.
- **SC-003**: The one-step process can be fully verified without a running database and without a running model.
- **SC-004**: The process is confirmed, automatically rather than by manual inspection, to have exactly one step.

## Assumptions

- "A plain dataclass" (per the task's origin node, BASE-5) is treated as settled, the same way earlier features treated their own named tools (Alembic in 1c3, Docker in 1c4) as a given rather than an open choice.
- The graph-building library is LangGraph, as named directly in the task description and already listed in the project's own technology list; this is not treated as an open choice.
- Which values are list-shaped versus dictionary-shaped (for example, the plan versus the results) is an implementation detail left to the planning phase — this spec only requires that every such value starts out empty, not which exact empty-collection shape each one takes.
- The automated check that no agent-layer file imports from the API or database layers is explicitly out of scope for this feature (FR-008 is a design rule to follow here, not a new automated test to add) — that general-purpose check is feature 1e's job, per `docs/nodes/01-project-base.md`'s BASE-7.
- No route calls this process yet; that connection arrives in feature 1d3.
