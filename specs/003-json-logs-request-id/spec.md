# Feature Specification: JSON logs and request id

**Feature Branch**: `003-json-logs-request-id`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Feature 1b2, JSON logs and request id, from docs/nodes/01-project-base.md (the part BASE-3 rest). Add only these two things on top of 1b: 1. Every log line is one line of JSON with at least these fields: time, level, message, request_id. Same helper as now, so the no-leak rule still holds. 2. Every response carries an X-Request-ID header. If the caller sends one, reuse it; otherwise make a new one. The same id is in that request's log line. Add one small test for each. Do not add a database, Docker, login, models or any new route. Use uv for packages. Keep the spec short and in plain English."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Logs can be parsed and searched by machine (Priority: P1)

Someone looking at the app's logs (a person or a log tool) can read every line as structured data instead of free text, so they can filter, search and alert on fields like level or time without guessing at a text format.

**Why this priority**: Without structured logs, finding anything in the logs means reading free text by eye. This is the core value of the feature and has to work before request correlation is useful.

**Independent Test**: Start the app, call `/healthz`, and read the log output. Every line produced must parse as JSON and contain at least `time`, `level`, `message` and `request_id`.

**Acceptance Scenarios**:

1. **Given** the app has just started, **When** it writes its startup log line, **Then** that line is one JSON object with `time`, `level`, `message` and `request_id` fields.
2. **Given** the app is running, **When** any request is handled, **Then** the log line for that request is one JSON object with the same four fields, and parsing it never fails.

---

### User Story 2 - One id ties a request to its log line (Priority: P2)

A caller (a person or another system) can see which log line belongs to their request, either by reading the id the app hands back to them or by supplying their own id up front so it matches their own records.

**Why this priority**: This builds on User Story 1 (JSON logs must exist first) and turns "a line of JSON" into something actually useful for tracing one request through the logs.

**Independent Test**: Call `/healthz` without a request id header, then again with one supplied. In both cases, the id returned in the response header is the same id that appears in that request's log line; in the second case, it is also the exact id that was sent.

**Acceptance Scenarios**:

1. **Given** a caller sends a request without an `X-Request-ID` header, **When** the app handles it, **Then** the response carries a new `X-Request-ID` header, and that same id appears in the `request_id` field of that request's log line.
2. **Given** a caller sends a request with an `X-Request-ID` header set to some value, **When** the app handles it, **Then** the response carries that exact same value back in its `X-Request-ID` header, and that same value appears in the `request_id` field of that request's log line.

---

### Edge Cases

- What happens when the caller sends an empty `X-Request-ID` header? It is treated the same as not sending one: the app generates a new id.
- What happens when two requests arrive at the same time? Each gets its own id; one request's log line never shows another request's id.
- What happens to the startup log line, which isn't tied to any request? It is still one JSON line with all four required fields (see Assumptions for what `request_id` holds when there is no request).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every line the app logs MUST be exactly one line of valid JSON.
- **FR-002**: Every JSON log line MUST include at least these fields: `time`, `level`, `message`, `request_id`.
- **FR-003**: All log lines MUST continue to go through the one existing logging helper, so the existing rule still holds: at `INFO` level and above, logs never contain message text, prompts or tool arguments.
- **FR-004**: Every HTTP response the app sends MUST carry an `X-Request-ID` header.
- **FR-005**: When an incoming request carries a non-empty `X-Request-ID` header, the app MUST reuse that exact value as the response's `X-Request-ID` and as the `request_id` in that request's log line.
- **FR-006**: When an incoming request carries no `X-Request-ID` header, or an empty one, the app MUST generate a new id and use it as the response's `X-Request-ID` and as the `request_id` in that request's log line.
- **FR-007**: For any one request, the `request_id` in its log line MUST exactly match the `X-Request-ID` header in its response.
- **FR-008**: One test MUST confirm that a log line produced by the app is valid JSON containing the four required fields.
- **FR-009**: One test MUST confirm the id behavior: a supplied `X-Request-ID` is echoed back and matches the log line; an omitted one still produces a response header and log line that agree with each other.
- **FR-010**: The app MUST NOT gain a database, Docker setup, login, data models, or any new route as part of this feature.
- **FR-011**: A supplied `X-Request-ID` is reused only if it is at most 64 characters long and holds only letters, digits, dashes and underscores. Any other value is treated like a missing header: the app generates a new id. This keeps long or sensitive text sent by a caller out of the logs.
- **FR-012**: Calling the startup logging setup more than once MUST NOT duplicate log output: each event is written as one line.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every log line the app produces, including its startup line, can be parsed as JSON by a standard JSON parser, with zero parse failures.
- **SC-002**: Given any one response's `X-Request-ID`, searching the logs for that exact value finds the log line for that specific request, and only that request.
- **SC-003**: A caller who supplies their own request id sees that same id in the response header every time, with no exceptions.
- **SC-004**: The existing guarantee that `INFO`-level logs never contain message text, prompts or tool arguments continues to hold after this change, confirmed by the existing and new tests.

## Assumptions

- The startup log line has no real request behind it. It is still one JSON line with all four required fields; `request_id` for that one line holds a placeholder value (for example, an empty string) rather than a real request's id.
- "Generate a new id" means a standard, effectively-unique identifier (for example, a UUID); the exact format is an implementation detail left to planning.
- This feature only adds a response header and changes the log line's format; it does not change any response body.
- An empty `X-Request-ID` header value is treated the same as a missing header: the app generates a new id rather than reusing an empty string.
- Everything out of scope for feature 1b (database, Docker, login, models, new routes) stays out of scope here too.
