# Feature Specification: Connect and readyz

**Feature Branch**: `006-connect-and-readyz`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Feature 1c2, Connect and readyz, from docs/nodes/01-project-base.md (BASE-2, second step of slice 1c). Add only this on top of 1c1: 1. The app can connect to the PostgreSQL started by Docker Compose. The connection address is built in code from the settings POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_PORT (default 5432) and POSTGRES_HOST (default localhost), all read from backend/.env. The three database name, user and password settings become required, so a missing one stops the app and names it, like APP_ENV. The password is never written to logs or error messages. 2. A new route GET /readyz. It runs one trivial query. If the database answers, it returns 200 with {\"status\": \"ok\"}. If the database cannot be reached within 2 seconds, it returns 503 with {\"status\": \"database unavailable\"}. The app itself must still start when the database is stopped, and GET /healthz must keep working then. 3. Everything that talks to the database lives in one small folder, backend/app/db/. The route only calls one function from it. Tests, all offline with no Docker needed: one proves /readyz returns 503 when nothing is listening on the database port; one proves a missing POSTGRES_PASSWORD stops Settings and names it; the existing tests keep passing. The quickstart also has a manual check: with Docker running /readyz returns ok, after docker compose stop /readyz returns 503, after docker compose start it returns ok again. Do not add Alembic, tables, a Dockerfile for the app, login, models or other routes. New packages are allowed only for the database connection (SQLAlchemy and a PostgreSQL driver), added with uv. Keep the spec short and in plain English."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Know whether the app can actually reach the database (Priority: P1)

A developer or deployment system needs to know, without guessing, whether the running app can currently reach its database, so traffic is not sent to an app that cannot serve real requests, and so stopping the database during local development is visible rather than silent.

**Why this priority**: This is the one new capability this feature exists to deliver. Everything else (the connection settings) only exists to support it.

**Independent Test**: Can be fully tested by starting the app with the database running, requesting the readiness check, and confirming it reports ready; then stopping the database and confirming the same check reports not ready within a couple of seconds, without the app itself crashing or needing a restart.

**Acceptance Scenarios**:

1. **Given** the database is running and reachable, **When** a caller requests the app's readiness, **Then** the app responds with success and a ready status.
2. **Given** the database is stopped or unreachable, **When** a caller requests the app's readiness, **Then** the app responds within 2 seconds with a failure status naming the database as unavailable.
3. **Given** the database is unreachable, **When** a caller requests the app's existing basic liveness check instead, **Then** the app still responds normally — the app process itself is fine even though the dependency is down.

---

### User Story 2 - Fail fast on missing database credentials (Priority: P2)

A developer configuring the app for the first time must be told immediately, by name, when a required database setting is missing, instead of the app starting normally and only failing confusingly the first time it tries to use the database.

**Why this priority**: Protects against a confusing runtime failure, but only matters once the app can report readiness at all (User Story 1), so it comes second.

**Independent Test**: Can be fully tested by building the app's settings with the database name, user, or password left out, and confirming that building settings fails immediately with a message naming that specific missing setting — no database or network connection needed.

**Acceptance Scenarios**:

1. **Given** one of the three required database settings (name, user, password) is missing, **When** the app's settings are loaded, **Then** loading fails and the error names that missing setting.
2. **Given** all three required settings are present, **When** the app's settings are loaded, **Then** loading succeeds, whether or not the optional host and port settings are also present.

---

### User Story 3 - Database credentials never leak (Priority: P3)

Anyone reading application logs or API responses must never be able to recover the database password from them, so the database stays protected even if logs or error output are shared or exposed.

**Why this priority**: A safety guarantee that applies across the other two stories, not a new user-facing behavior, so it is lowest priority even though it is non-negotiable.

**Independent Test**: Can be fully tested by triggering a failed database connection attempt and inspecting everything written to logs and everything returned by the readiness check, confirming the password value never appears in either.

**Acceptance Scenarios**:

1. **Given** the database is unreachable, **When** the app logs the failed connection attempt, **Then** the log entry does not contain the database password.
2. **Given** the database is unreachable, **When** a caller requests the readiness check, **Then** the response body does not contain the database password.

### Edge Cases

- What happens if the database answers, but very slowly? If it does not answer within 2 seconds, the readiness check treats it the same as unreachable and reports not ready.
- What happens if `backend/.env` is missing the database settings entirely (not just the password)? Same outcome as a missing password: the app fails to start and names the specific missing setting.
- What happens if the host or port point at the wrong address rather than a stopped database? The readiness check still reports not ready after its 2-second timeout; it does not distinguish "database stopped" from "wrong address" — both look like "unreachable" to a caller.
- What happens to `GET /healthz` while the database is down? It keeps returning 200 `{"status": "ok"}` exactly as before; it never touches the database.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The application MUST build its database connection address from five settings — database name, user, password, host, and port — all read from the app's existing local settings file.
- **FR-002**: The database name, user and password settings MUST be required; the app MUST fail to start and name the specific missing setting when any one of them is absent, the same way it already does for its existing required setting.
- **FR-003**: The host setting MUST be optional, defaulting to `localhost` when not set; the port setting MUST be optional, defaulting to `5432` when not set.
- **FR-004**: The project MUST provide a new readiness check, reachable at `GET /readyz`, separate from the existing basic liveness check at `GET /healthz`.
- **FR-005**: The readiness check MUST attempt one simple query against the database and respond with HTTP 200 and `{"status": "ok"}` when the database answers.
- **FR-006**: The readiness check MUST respond with HTTP 503 and `{"status": "database unavailable"}` when the database does not answer within 2 seconds, rather than waiting indefinitely.
- **FR-007**: The existing basic liveness check (`GET /healthz`) MUST keep responding successfully even when the database is unreachable or stopped.
- **FR-008**: The application process itself MUST start successfully even when the database is unreachable at startup; only the readiness check reflects the database's state, never the app's ability to start.
- **FR-009**: The database password MUST NOT appear in any log entry or any response body produced by the readiness check or by a failed connection attempt.
- **FR-010**: All code that talks to the database MUST live together in one place, kept separate from the routing code, so the readiness-check route only calls one function from it.

### Key Entities

- **Database connection settings**: The five values (host, port, name, user, password) needed to build the one address the app uses to reach the database. Name, user and password are required; host and port are optional with documented defaults.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: When the database is reachable, a caller requesting the readiness check receives a ready response, every time.
- **SC-002**: When the database is unreachable, a caller requesting the readiness check receives a not-ready response within 2 seconds, every time, never waiting longer.
- **SC-003**: A missing database name, user, or password setting stops the application from starting 100% of the time, with a message naming the specific missing setting.
- **SC-004**: The existing basic liveness check keeps responding successfully 100% of the time, regardless of whether the database is reachable.
- **SC-005**: Inspecting application logs and readiness-check responses after a failed database connection never reveals the configured database password.

## Assumptions

- The database, when reachable, is the one already started by the project's existing Docker Compose setup (feature 1c1); this feature does not add any other way to provision a database.
- "Reachable within 2 seconds" is a per-request timeout, not a retry budget; the readiness check does not retry internally before reporting not ready.
- On a machine where the default host resolves to more than one address (for example, `localhost` resolving to both an IPv6 and an IPv4 loopback address), the underlying database driver may try each address with its own timeout before giving up, so the actual wait when the database is unreachable can be a small multiple of 2 seconds rather than exactly 2. This is a known, accepted limitation of the per-request timeout described above, not a guarantee that 2 seconds is a hard ceiling on every machine.
- No user-facing routes beyond the one readiness check are added; this feature does not expose the database connection settings or any database content through any API.
- The default host (`localhost`) and port (`5432`) match how the database is reachable from the app on a developer's own machine when both run outside Docker; connecting from inside a container is a later slice (1c4) and out of scope here.
- Creating tables or running migrations is out of scope; the readiness check only needs the database to answer a trivial query, not to hold any application data yet (that is slice 1c3).
