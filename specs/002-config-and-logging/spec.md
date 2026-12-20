# Feature Specification: Config and logging

**Feature Branch**: `002-config-and-logging`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Feature 1b, Config and logging, from docs/nodes/01-project-base.md. Add only these two things on top of 1a: 1. Settings read from environment variables, with a .env.example file listing every name and no real secrets. The app must not start if a required setting is missing, and it must say which one. 2. Logging that never writes message text, prompts or tool arguments at INFO and above. Add one small test for each. Do not add a database, Docker, login, models or any new route. Use uv for packages. Keep the spec short and in plain English."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The app refuses to start when it is misconfigured (Priority: P1)

A developer sets up the app on a new machine, or changes the environment it runs in. If a setting the app needs is missing, the app must not start partway and then behave strangely — it must stop right away and say exactly which setting is missing, so the developer can fix it in seconds instead of guessing.

**Why this priority**: This is the core new behavior of this feature. Without it, a missing setting would cause a confusing failure later, deep inside a request, instead of a clear failure at startup.

**Independent Test**: Start the app with a required setting removed from the environment. Confirm it stops immediately and names the missing setting. Put the setting back and confirm the app starts normally, exactly as it did in Feature 1a.

**Acceptance Scenarios**:

1. **Given** every required setting is present in the environment, **When** the app starts, **Then** it starts normally, the same as before this feature existed.
2. **Given** one required setting is missing from the environment, **When** the app is started, **Then** it stops immediately and the output names that specific setting.

---

### User Story 2 - Logs never leak what people said or what the app sent to a tool (Priority: P2)

A developer or operator looks at the app's log output while it is running. The log output must never contain the text of a user's message, the text of a prompt, or the arguments passed to a tool — only facts about what happened (such as "a request was handled"), never the content itself.

**Why this priority**: This protects user privacy and sensitive data from ending up in log files, which are often stored, forwarded, or viewed by more people than the data itself should reach. It depends on the app already running and producing log output, so it naturally follows User Story 1.

**Independent Test**: Cause the app to log a line while handling a known piece of text (for example, by calling the existing `/healthz` route, or a small test action). Confirm the captured log output does not contain that text anywhere.

**Acceptance Scenarios**:

1. **Given** the app is running and producing logs, **When** a log line is written at INFO level or a more severe level, **Then** that log line contains no message text, no prompt text, and no tool-call arguments.
2. **Given** a specific piece of sample text (standing in for a user message), **When** the app logs while that text is in play, **Then** that exact text does not appear anywhere in the captured log output.

---

### Edge Cases

- What happens when more than one required setting is missing at once? The app only has to name at least one of them; it does not need to list every missing setting in a single run.
- What happens when an optional (non-required) setting is missing? The app must still start normally.
- What happens when a required setting is present but set to an empty value? Out of scope for this feature — treated as "present" for now; only a fully missing setting must block startup.
- What happens to log lines below INFO level (for example, a lower "debug" level)? Out of scope for this feature — the no-leak rule in this spec applies only at INFO level and above, matching the project's non-negotiable logging rule.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The app MUST read all of its configuration values from environment variables, not from values written into the code.
- **FR-002**: The project MUST include a `.env.example` file that lists the name of every configuration variable the app reads. It MUST NOT contain any real secret value (only placeholders or blanks).
- **FR-003**: The app MUST stop at startup, before it can handle any request, if a required configuration variable is not set in the environment.
- **FR-004**: When the app stops for a missing required configuration variable, its output MUST name that specific variable, so a developer does not have to search the code to find it.
- **FR-005**: The app MUST continue to start normally when every required configuration variable is present, producing the same behavior as Feature 1a (`GET /healthz` still returns `{"status": "ok"}`).
- **FR-006**: The app MUST produce log output while it is running.
- **FR-007**: Log lines written at INFO level or any more severe level MUST NOT contain message text, prompt text, or tool-call arguments.
- **FR-008**: One automated test MUST verify the missing-configuration behavior described in FR-003 and FR-004.
- **FR-009**: One automated test MUST verify the no-leak logging behavior described in FR-007.

### Key Entities

- **Settings**: The app's configuration, as a flat set of named values read from the environment at startup. Not stored anywhere; not a database table; exists only for the lifetime of the running app.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer who removes a required setting and starts the app sees, within seconds and without reading any code, an error that names the exact setting that is missing.
- **SC-002**: A developer who has every required setting in place sees the app start and respond at `/healthz` with the same JSON body as before this feature. The only new run step is setting the required setting, `APP_ENV`.
- **SC-003**: A developer inspecting the app's log output while it handles a request cannot find any message text, prompt text, or tool-call arguments in that output.
- **SC-004**: Both new automated tests (one per behavior above) pass every time they are run, offline, with no dependency on a real environment file or network access.

## Assumptions

- The exact names of the configuration variables, and which of them are required versus optional, are decided when this feature is planned (`/speckit-plan`); this spec fixes the required *behavior* (read from environment, fail fast and name the missing one, never commit secrets), not the specific variable list.
- This feature only has to prove the fail-fast behavior exists; it does not need every current setting to be "required" — at least one required setting is enough to demonstrate and test the behavior.
- The JSON log formatting and the `X-Request-ID` correlation header described for Slice 1b in `docs/nodes/01-project-base.md` are deferred to a later feature; this spec covers only the two behaviors the user explicitly asked for (settings and the no-leak logging rule).
- No database, Docker, login, data models, or new routes are introduced by this feature, matching Feature 1a's scope rules.
- Packages continue to be managed with `uv`, as established in Feature 1a.
