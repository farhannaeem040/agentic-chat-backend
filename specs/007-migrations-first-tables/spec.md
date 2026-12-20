# Feature Specification: Migrations and first tables

**Feature Branch**: `007-migrations-first-tables`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Feature 1c3, Migrations and first tables, from docs/nodes/01-project-base.md (BASE-6 Alembic part, third step of slice 1c). Add only this on top of 1c2: Alembic sets up and tears down three tables (threads, messages, runs) using a hand-written first migration and the same database settings as the app; the table definitions live in one models file; a settings sync check guards .env.example against drift."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create the database structure the app will need (Priority: P1)

A developer setting up the project for the first time needs the database to have the right tables before any feature that stores data can be built. They run one command and the three tables the app will use (threads, messages, runs) are created, with no hand-written SQL and no password typed into a config file.

**Why this priority**: Nothing that stores data can be built until the tables exist. This is the foundation every later data feature depends on.

**Independent Test**: Start from an empty database (via Docker), run the upgrade command, and confirm the three tables exist with their expected columns.

**Acceptance Scenarios**:

1. **Given** a running, empty PostgreSQL database, **When** the developer runs the upgrade command from `backend/`, **Then** the `threads`, `messages` and `runs` tables are created.
2. **Given** the tables already exist from a previous upgrade, **When** the developer runs the upgrade command again, **Then** nothing changes and no error occurs.
3. **Given** the connection settings come from the same configuration the app already uses, **When** the developer inspects how the upgrade command connects, **Then** no password appears written in any checked-in file.

---

### User Story 2 - Remove the database structure cleanly (Priority: P2)

A developer who wants to reset their local database, or undo a mistake, needs a reliable way to remove the tables this feature created, without manually dropping them one by one.

**Why this priority**: A safe way to undo table creation is what makes it safe to experiment locally, but it is secondary to creating the tables in the first place.

**Independent Test**: With the three tables present, run the downgrade command and confirm all three are gone.

**Acceptance Scenarios**:

1. **Given** the three tables exist, **When** the developer runs the downgrade command from `backend/`, **Then** `threads`, `messages` and `runs` are all removed.
2. **Given** the tables have just been removed, **When** the developer runs the upgrade command again, **Then** the three tables are recreated successfully.

---

### User Story 3 - Keep the settings documentation trustworthy (Priority: P3)

Anyone adding a new setting to the app in the future relies on `backend/.env.example` always listing every setting the app actually reads. Without a check, it's easy to add a setting to the code and forget to document it, leaving new developers unable to configure their own `.env` correctly.

**Why this priority**: This is a safety net for future work, not something end users of the running app ever see, so it matters less than the tables themselves existing.

**Independent Test**: Run the automated test suite offline; confirm one test fails on its own if a setting name is removed from `.env.example` while remaining in the Settings class, and passes when the two stay in sync.

**Acceptance Scenarios**:

1. **Given** every setting the app defines is listed in `backend/.env.example`, **When** the settings sync check runs, **Then** it passes.
2. **Given** a setting exists in the app's configuration but is missing from `backend/.env.example`, **When** the settings sync check runs, **Then** it fails and names the missing setting.

---

### Edge Cases

- What happens if the upgrade command is run while the database is unreachable? It fails with a clear error and creates no tables, rather than leaving some tables created and others missing.
- What happens if the downgrade command is run when the tables don't exist? This is out of scope for this feature's guarantees; the standard migration-tool behavior applies.
- What happens to `threads`/`messages`/`runs` rows if a thread is deleted while messages or runs still reference it? Out of scope for this feature — no code that reads or writes rows is added here, only the table structure.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST provide a migration tool, set up in `backend/migrations/`, whose commands are run from `backend/`.
- **FR-002**: Running the upgrade command MUST create exactly three tables: `threads`, `messages`, `runs`.
- **FR-003**: Running the upgrade command a second time, with no schema changes in between, MUST leave the database unchanged and MUST NOT raise an error.
- **FR-004**: Running the downgrade command MUST remove all three tables.
- **FR-005**: The migration tool MUST build its database connection from the same application settings the running app already uses (database name, user, password, host, port), MUST NOT read or store those values from any other source, and the password MUST NOT appear written in any checked-in configuration file.
- **FR-006**: The `threads` table MUST have columns: an id, a user id, and a creation timestamp.
- **FR-007**: The `messages` table MUST have columns: an id, a reference to the thread it belongs to, a role (for example "user" or "assistant"), the message content, and a creation timestamp.
- **FR-008**: The `runs` table MUST have columns: an id, a reference to the thread it belongs to, a status (for example "running", "done" or "failed"), a creation timestamp, and an optional finished-at timestamp.
- **FR-009**: Every id in these tables MUST be generated by the application, not by the database, so the app can know a new row's id before saving it.
- **FR-010**: Every timestamp in these tables MUST be timezone-aware and stored in UTC.
- **FR-011**: The table definitions MUST live in exactly one file, alongside the project's other database code.
- **FR-012**: The first migration MUST be easy for a person to read and review by hand, not left as an uninspected auto-generated file.
- **FR-013**: The project MUST have one automated, offline check confirming that every setting name the app's configuration class defines also appears in `backend/.env.example`, so the two can never silently drift apart.
- **FR-014**: This feature MUST NOT add any code that reads or writes rows in these tables, any new API route, a Dockerfile for the app, login, or any table beyond `threads`, `messages` and `runs`.
- **FR-015**: Every column MUST be required (never empty) except the optional finished-at timestamp on `runs`. Deleting a thread MUST also delete that thread's messages and runs, so a conversation can be removed completely in one step.

### Key Entities

- **Thread**: A conversation. Has an id, the id of the user it belongs to, and when it was created. Later features will add rows to it; this feature only defines its shape.
- **Message**: One message inside a thread. Has an id, which thread it belongs to, who sent it (a role such as "user" or "assistant"), its text content, and when it was created.
- **Run**: One attempt by the app to handle a message inside a thread. Has an id, which thread it belongs to, its status (for example "running", "done" or "failed"), when it started, and when it finished (if it has).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer with a running, empty database can have all three tables created with a single command, in under 10 seconds.
- **SC-002**: Running that same command twice in a row never produces an error or a different result the second time.
- **SC-003**: A developer can remove all three tables and recreate them again, ending up in the same state as the first creation, with a single command each way.
- **SC-004**: 100% of the settings the app's configuration defines are documented in `backend/.env.example`, verified automatically rather than by manual review.
- **SC-005**: No database password ever appears in a file checked into the project's source control.

## Assumptions

- The database itself (PostgreSQL in Docker) already exists from feature 1c1, and the app's connection settings already exist from feature 1c2; this feature only adds table structure on top of them.
- "The app creates ids itself" means the application generates each row's id value (e.g. a UUID) before insert, rather than relying on a database-generated default — this keeps id creation testable without a live database.
- The migration tool is Alembic, as named directly in the task description's origin node (BASE-6) and already assumed by the surrounding project documentation; this is not treated as an open choice.
- Only one migration is needed for this feature, covering all three tables at once, since they are introduced together and have no prior schema to incrementally evolve from.
- "Plain and readable columns" means ordinary, descriptively-named columns with standard types (text, timestamp, UUID) and no attempt yet at indexes, constraints beyond basic foreign keys, or performance tuning — those are not called for here and would be premature before any feature reads or writes rows.
