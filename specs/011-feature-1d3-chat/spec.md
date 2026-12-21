# Feature Specification: Chat route

**Feature Branch**: `011-feature-1d3-chat`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Feature 1d3, Chat route, from docs/nodes/01-project-base.md (third step of slice 1d). Add only this on top of 1d2: a POST chat route that takes a message, rejects anything else in the body (so a caller can never supply their own user id), runs the existing graph through one services-layer function, and replies with the same fixed placeholder text as before. The user id is a fixed placeholder until login exists. The route never reads a user id from the request. Message text must never appear in logs."

## Clarifications

### Session 2026-12-21

- Q: Should the chat route write a separate debug-level log line containing the full message text
  whenever the project's environment setting is not production, while the existing INFO-and-above
  no-message-text rule still applies everywhere? → A: Yes, gated by environment, not just log level:
  a debug-level log line with the full message appears only when the project's environment setting
  is `local` or `test`; in `prod`, the message never appears in logs regardless of log level.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send a message and get a reply (Priority: P1)

A caller sends a chat message to the project's one chat endpoint and gets back a reply, proving the
endpoint, the one function that runs the existing graph, and the existing graph are now wired
together end to end — even though the reply itself is still the fixed placeholder text from earlier
features.

**Why this priority**: This is the whole point of this feature: without a reachable endpoint, nothing
built so far (the state, the graph, its eleven steps) can be reached from outside the project at all.

**Independent Test**: Send the project's own refund-dispute message to the endpoint and confirm a
successful reply carrying the fixed placeholder text.

**Acceptance Scenarios**:

1. **Given** the project is running, **When** a caller sends the refund-dispute message to the chat
   endpoint, **Then** the call succeeds and the reply carries the fixed placeholder text "Not built
   yet".
2. **Given** that same successful call, **When** a caller looks at the response, **Then** it carries a
   request-tracking identifier, matching how every other route in the project already behaves.

---

### User Story 2 - Bad or oversized input is rejected before anything runs (Priority: P2)

A caller sends a message that is missing, empty, too long, or accompanied by extra fields (in
particular a field trying to name a user id), and the request is rejected before the graph runs at
all, so no step of the project ever sees invalid input and no caller can ever claim to be a
different user than the one the project itself assigns.

**Why this priority**: Without this, the endpoint would either crash on bad input or, worse, let a
caller hand the project its own choice of user id — breaking the project's standing rule that a user
id never comes from the request.

**Independent Test**: Send a request with an empty message, then one with an overly long message,
then one with an extra field, and confirm each one is rejected the same way, without a reply being
generated.

**Acceptance Scenarios**:

1. **Given** the chat endpoint, **When** a caller sends a message that is empty, **Then** the request
   is rejected and no reply is generated.
2. **Given** the chat endpoint, **When** a caller sends a message over the length limit, **Then** the
   request is rejected and no reply is generated.
3. **Given** the chat endpoint, **When** a caller sends a request body with an extra field (for
   example, their own user id), **Then** the request is rejected and no reply is generated.

---

### User Story 3 - Message text never reaches the logs in production, and stays a debug aid elsewhere (Priority: P3)

An operator reviewing the project's logs for a production chat request must never be able to read
what the caller actually said. Outside production — while developing locally or running the
project's own automated tests — a separate, clearly lower-priority log line carries the full message
text instead, so a developer debugging a run can still see what was sent.

**Why this priority**: This is the first real enforcement of the project's standing no-leak rule in
production, while still giving developers the one thing they need outside production — getting it
right here sets the pattern every later feature that logs a request must follow.

**Independent Test**: With the project's environment setting at production, send a message
containing distinctive text, capture everything written to the logs during that call, and confirm
the distinctive text appears nowhere in it, at any log level. With the environment setting at local
development or test, send the same message and confirm the distinctive text does appear, in a
debug-level log line.

**Acceptance Scenarios**:

1. **Given** a chat request with a distinctive, identifiable message and the project's environment
   setting at production, **When** the request is handled and logged, **Then** the captured log
   output does not contain that message's text anywhere, regardless of log level.
2. **Given** that same chat request with the environment setting at local development or test,
   **When** the request is handled and logged, **Then** a debug-level log line contains the
   message's full text.

---

### Edge Cases

- What happens when the message field is missing entirely from the request body? It is rejected the
  same way an empty message is — the field is required.
- What happens when the message is exactly at the length limit? It is accepted; only a message
  longer than the limit is rejected.
- What happens when the caller supplies a user id in the request body? It is rejected outright as an
  unrecognized extra field — not silently ignored, and never used in place of the project's own
  placeholder user id.
- What happens to the user id while login (a later feature) does not exist yet? Every chat request is
  attributed to the same fixed placeholder identity, never read from anything the caller sent.
- What happens if a production instance is accidentally run at a debug log level? The message text
  still never appears in the logs — in production, the no-leak guarantee is tied to the project's
  environment setting, not to which log level happens to be active.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST provide one endpoint that accepts a chat message and returns a reply.
- **FR-002**: The endpoint MUST require the message and MUST reject a request whose message is
  missing or empty.
- **FR-003**: The endpoint MUST reject a request whose message is longer than 4000 characters.
- **FR-004**: The endpoint MUST reject a request body that contains any field other than the message,
  so that a caller can never supply their own user id or any other value through this endpoint.
- **FR-005**: A request that passes these checks MUST receive a successful reply carrying the fixed
  placeholder text "Not built yet", unchanged from the existing graph built in earlier features.
- **FR-006**: The endpoint itself MUST hold no behavior beyond accepting the request and returning
  the result handed back to it — all of the actual work (building a request's starting state, running
  the existing graph, producing the reply text) MUST happen in exactly one place outside the
  endpoint, so the endpoint can be read in full without following into that work.
- **FR-007**: The one place that does the actual work MUST NOT be reachable by, or visible to, any
  other endpoint the project may add later except by going through it the same way.
- **FR-008**: The existing graph MUST be assembled once when the project starts running, not freshly
  for every request.
- **FR-009**: Every chat request MUST be attributed to the same fixed placeholder user identity until
  a later feature adds real login; the endpoint MUST NOT read a user id from the request body, from
  any other part of the request, or from anywhere else a caller could influence.
- **FR-010**: In production, everything written to the logs while a chat request is handled MUST NOT
  contain the text of the message the caller sent, regardless of log level. Outside production
  (local development or the project's own test runs), a debug-level log line MUST contain the
  message's full text, to support local debugging; this is the one place in the project where the
  message text is intentionally logged.
- **FR-011**: A successful or rejected call to the endpoint MUST carry the same request-tracking
  identifier the project's other endpoints already attach to their responses.
- **FR-012**: This feature MUST NOT add login, any reading from or writing to the project's database,
  any call to a model, any tool, streaming output, or any endpoint beyond the one described here.
- **FR-013**: This feature MUST NOT add any new package dependency.

### Key Entities

- **Chat request**: What a caller sends to the endpoint — a single required message, and nothing
  else. Any other field makes the whole request invalid.
- **Chat reply**: What the endpoint sends back on success — a single reply field, currently always
  the fixed placeholder text from earlier features.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Sending the project's own refund-dispute message to the endpoint succeeds and returns
  the fixed placeholder reply, every time, checked automatically rather than by manual inspection.
- **SC-002**: An empty message, an over-length message, and a request with an extra field are each
  rejected before any reply is generated, every time.
- **SC-003**: Every successful or rejected call to the endpoint carries a request-tracking
  identifier.
- **SC-004**: In production, a message containing distinctive text never appears anywhere in the
  logs captured during that request's handling, every time, regardless of log level; outside
  production, that same distinctive text does appear, every time, in a debug-level log line.

## Assumptions

- Automated enforcement of the api, services and agent layer rule across the whole project arrives
  in feature 1e (docs/nodes/01-project-base.md). This feature follows the rule by hand and adds one
  small test that the route file does not import the agent.

- "Empty" means a message with zero characters; a message made only of spaces is treated as
  non-empty and accepted, since the feature description does not ask for trimming and no later
  feature yet depends on it.
- The length limit (4000 characters) is counted in characters, matching how the feature description
  states it; no separate byte-size limit is introduced by this feature.
- The fixed placeholder user identity's exact value and the comment explaining it (that it will come
  only from the verified login token once that exists) are an implementation choice for the planning
  phase, not a product decision — this spec only requires that the identity is fixed, placeholder,
  and never read from the request.
- The request-tracking identifier behavior already exists on the project's other routes (per the
  project's own standing practice); this feature only requires the chat endpoint to follow the same
  existing pattern, not invent a new one.
- Rejecting a request under FR-002, FR-003, or FR-004 uses the same client-error response the project
  already uses elsewhere for invalid input, so this spec does not need to invent a new rejection
  format.
- "Production" and "outside production" (FR-010, SC-004, User Story 3) map onto the project's own
  existing environment setting, which already distinguishes a production environment from the
  others; this feature does not introduce a new setting for this purpose.
