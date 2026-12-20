# Feature Specification: Postgres in Docker

**Feature Branch**: `005-postgres-docker`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Feature 1c1, Postgres in Docker, from docs/nodes/01-project-base.md (BASE-6, first step only). Add only this on top of 1b3: 1. A backend/docker-compose.yml that starts PostgreSQL only (a pinned version, for example postgres:16), with a named volume so data survives a restart, a health check, and the port 5432 on localhost. The app is NOT in Docker yet; it still runs with uv run. 2. All database values come from the file backend/.env, never from variables typed in the shell: POSTGRES_DB, POSTGRES_USER and POSTGRES_PASSWORD. Compose reads that file automatically. Compose must refuse to start with a clear message if POSTGRES_PASSWORD is missing from it. backend/.env.example lists the three names with no real password, and the quickstart says to copy it to .env first. 3. Settings must ignore extra variables in .env, so the POSTGRES lines in the same file do not stop the app from starting. 4. Run commands in the quickstart: copy .env.example to .env and fill it in, docker compose up -d, a check that the database accepts a connection (docker compose exec db psql -U <user> -d <db> -c \"select 1\"), docker compose down. Add one small test: write a temporary .env file that holds APP_ENV and the three POSTGRES lines, build Settings from that file, and confirm it loads without an error. Do not add a SQL library, Alembic, tables, a readyz route, a Dockerfile for the app, login, models or new routes. Keep the spec short and in plain English."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a database for local development (Priority: P1)

A developer wants a real PostgreSQL database running on their machine, without installing PostgreSQL by hand, so the app can eventually read and write real data. They set their own database name, user and password once, then start the database with one command.

**Why this priority**: Nothing in slice 1c can proceed without a running database. This is the smallest piece that unblocks the rest of the database work.

**Independent Test**: Can be fully tested by copying the example settings file, filling in a password, starting the database with one command, and successfully running a test query against it, without writing or running any application code.

**Acceptance Scenarios**:

1. **Given** a filled-in `backend/.env` with a database name, user and password, **When** the developer starts the database, **Then** PostgreSQL becomes available on `localhost:5432` and accepts connections using those values.
2. **Given** the database is running and has received some data, **When** the developer stops and restarts the database, **Then** the data already stored is still there.
3. **Given** the database was just started, **When** the developer checks its health, **Then** the system reports whether the database is ready to accept connections.

---

### User Story 2 - Refuse to start with a missing password (Priority: P2)

A developer forgets to set the database password in `backend/.env`. Starting the database must fail immediately with a clear message, instead of starting with a blank or guessable password.

**Why this priority**: Protects against an easy, dangerous mistake (an unprotected database), but the app cannot be used at all until User Story 1 works, so this comes second.

**Independent Test**: Can be fully tested by removing the password line from `backend/.env` and confirming that starting the database fails with a message naming the missing password, and that no database ends up running.

**Acceptance Scenarios**:

1. **Given** a `backend/.env` file with the password line missing or empty, **When** the developer tries to start the database, **Then** the start fails and the message names the missing password setting.

---

### User Story 3 - The app keeps starting while the database settings are present (Priority: P3)

The database values live in the same `backend/.env` file the app already reads for its own settings. Adding them must not stop the app from starting the way it does today.

**Why this priority**: Lower risk than the other two stories (it is a non-regression check), but still necessary so this feature does not break the app built in slices 1a-1b3.

**Independent Test**: Can be fully tested by building the app's settings from a `.env` file that also contains the three database lines, and confirming this succeeds with no error, independent of whether the database container is running.

**Acceptance Scenarios**:

1. **Given** a `.env` file with the app's existing settings plus the three database lines, **When** the app's settings are loaded, **Then** loading succeeds and the database lines cause no error.

### Edge Cases

- What happens when `backend/.env` does not exist at all? Starting the database fails, the same way it fails when the password line is missing, since the file holding it is absent.
- What happens if the developer sets the database password as a shell environment variable instead of putting it in `backend/.env`? That is out of scope for this feature: values are read only from `backend/.env`, so a password set only in the shell does not count as being set.
- What happens to already-stored data if the developer removes the named volume on purpose? Data loss is expected in that case; the volume only protects against stopping and restarting, not against the developer deleting it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST provide a way to start a single PostgreSQL database for local development, pinned to a specific PostgreSQL version.
- **FR-002**: The database's stored data MUST survive stopping and restarting the database.
- **FR-003**: The database MUST report its own health (whether it is ready to accept connections).
- **FR-004**: The database MUST be reachable from the developer's own machine on the standard PostgreSQL port, and MUST listen on the local address (`127.0.0.1`) only, so other machines on the network cannot reach it.
- **FR-005**: The application itself MUST NOT be started inside this container setup; it continues to run the way it runs today (via `uv run`).
- **FR-006**: The documented setup MUST read the database name, user and password from a local, git-ignored file (`backend/.env`), and MUST NOT tell the developer to type them in the shell. Docker Compose lets a shell variable of the same name override the file; this feature does not guard against that, and the quickstart warns about it.
- **FR-007**: Starting the database MUST fail with a clear, specific message when the password setting is missing or empty, and no database may end up running in that case.
- **FR-008**: The project MUST provide an example settings file that lists the three database setting names with no real password, so a developer can copy it and fill in their own values.
- **FR-009**: The documented setup steps MUST tell the developer to copy the example settings file to their own local file and fill it in before starting the database.
- **FR-010**: The documented setup steps MUST include a way to confirm the database accepts a connection, and a way to stop it cleanly.
- **FR-011**: Loading the application's own settings MUST continue to succeed when the same settings file also contains the three database values, even though the application does not use them yet.

### Key Entities

- **Database settings**: The three values (database name, user, password) needed to start and connect to the development database. Local-only, never committed, read from one file.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer with no PostgreSQL installed can have a working local database up and accepting connections within 5 minutes of following the setup steps.
- **SC-002**: Data written to the database is still present after the database is stopped and started again, 100% of the time.
- **SC-003**: Attempting to start the database with no password set fails every time, with a message that names the missing setting, and never silently starts an unprotected database.
- **SC-004**: The application continues to start successfully 100% of the time after the database settings are added to the shared settings file.

## Assumptions

- The developer already has Docker and Docker Compose available on their machine; installing those tools is out of scope.
- "PostgreSQL only" means no other service (the application, a database admin tool, etc.) is started by this setup.
- A pinned, well-known PostgreSQL version (for example, major version 16) is an acceptable default; the exact patch version is not significant to this feature.
- The standard PostgreSQL port (5432) is the default. A developer whose 5432 is already used sets the optional `POSTGRES_PORT` in `backend/.env` (for example 5433); nothing else detects or resolves a conflict.
- This feature only starts the database and proves the application's settings can tolerate the new values; the application does not yet connect to the database, create tables, or add a readiness route. Those are later slices (1c2 onward).
