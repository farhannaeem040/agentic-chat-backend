# Feature Specification: Run a web app

**Feature Branch**: `001-run-a-web-app`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Feature 1a from docs/roadmap.md: Run a web app. A developer runs one command and sees a web page respond. The project has a backend folder, one FastAPI app, one route GET /healthz that returns {\"status\": \"ok\"}, and one test that calls it. Out of scope: configuration, logging, database, Docker, the graph, login, models, any other route."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start the app and see it respond (Priority: P1)

A developer who is new to this project opens the `backend/` folder, runs one command, and sees a web page confirm the app is alive at a health check address.

**Why this priority**: This is the smallest possible proof that the project exists and runs. Nothing else in the project can be built or demonstrated until this works. It is the whole of this feature.

**Independent Test**: Can be fully tested by running the start command from the `backend/` folder and opening `http://localhost:8000/healthz` in a browser, and delivers visible proof the project runs.

**Acceptance Scenarios**:

1. **Given** the developer is in the `backend/` folder with dependencies installed, **When** they run the start command, **Then** the app starts and keeps running without an error.
2. **Given** the app is running, **When** the developer opens `http://localhost:8000/healthz` in a browser, **Then** the page shows exactly `{"status": "ok"}`.

---

### User Story 2 - Confirm the app works by running the test (Priority: P2)

A developer runs one test command and sees a single automated test pass, confirming the health check works without opening a browser.

**Why this priority**: Automated proof is what later features and CI will rely on. It matters less than the first story because a human can already confirm the app works by looking at the browser, but it is needed so the check can be repeated without a person.

**Independent Test**: Can be fully tested by running the test command from the `backend/` folder and seeing one test reported as passed, and delivers an automated, repeatable version of the first story's proof.

**Acceptance Scenarios**:

1. **Given** the developer is in the `backend/` folder with dependencies installed, **When** they run the test command, **Then** exactly one test runs and it passes.
2. **Given** the test suite, **When** it calls the health check, **Then** it checks both the response status and that the body is exactly `{"status": "ok"}`.

---

### Edge Cases

- What happens when the developer requests any path other than `/healthz`? The app returns the framework's normal "not found" response; no custom behavior is built for this.
- What happens when the start command is run from the wrong folder (not `backend/`)? The command fails to find the app; the spec's run instructions tell the developer the exact folder to run it from.
- What happens when a required dependency is not installed? The start or test command fails with an error naming the missing dependency; installing dependencies is a prerequisite documented in the run instructions, not a feature of the app itself.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST have a `backend/` folder containing the web app and its dependency list.
- **FR-002**: The app MUST expose exactly one route, `GET /healthz`.
- **FR-003**: The `GET /healthz` route MUST return the exact JSON body `{"status": "ok"}`.
- **FR-004**: The project MUST include exactly one automated test, and that test MUST call `GET /healthz` and verify the response.
- **FR-005**: The project MUST document, in plain English understandable by a developer new to Python, the exact command to start the app and the exact command to run the test.
- **FR-006**: The documented start command MUST, when followed from the `backend/` folder, make `http://localhost:8000/healthz` reachable in a browser.
- **FR-007**: The feature MUST NOT introduce configuration files, logging setup, a database, Docker, the request-handling graph, login, or any route other than `/healthz`.

### Key Entities

*(none — this feature has no data to model)*

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer new to the project can go from an empty terminal to seeing `{"status": "ok"}` in their browser at `http://localhost:8000/healthz` using only the documented instructions, with no help beyond this spec.
- **SC-002**: Running the documented test command reports exactly one test, and it passes, every time it is run, with no network access and no external service.
- **SC-003**: The documented start command works the same way every time it is run, with no manual setup step left undocumented.

## Assumptions

- The developer already has Python and a package installer (such as `pip`) available on their machine; installing Python itself is out of scope.
- "One command" to start the app means one command run from inside the `backend/` folder; changing into that folder first is an expected, documented prerequisite step, not a second command.
- The health check endpoint and its exact reply (`{"status": "ok"}`) are fixed by `docs/nodes/01-project-base.md` and are not a design choice open for reinterpretation.
- No separate "front end" page is built; "sees a web page respond" is satisfied by the browser rendering the JSON reply at `/healthz`.
