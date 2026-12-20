# Feature Specification: App in Docker

**Feature Branch**: `008-app-docker`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Feature 1c4, App in Docker, from docs/nodes/01-project-base.md (BASE-6, last step of slice 1c). Add only this on top of 1c3: a Dockerfile builds the app image; docker-compose.yml gains an app service that starts after the database is healthy, uses the database's address inside Docker, publishes its port locally only, and shares its log folder with the host; `docker compose up --build` from backend/ brings up a working app answering /healthz and /readyz; running on the host with uv still works; a .dockerignore keeps secrets out of the image, checked by one offline test."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run the whole backend with one command (Priority: P1)

A developer who only has Docker installed, with no Python or `uv` on their machine, wants to run the complete backend — database and app together — to try it out or hand it to someone else. They run one command from `backend/` and end up with a working app they can reach in a browser or with `curl`.

**Why this priority**: This is the feature's whole purpose and the last step of slice 1c: with it, the backend runs anywhere Docker runs, with no other tooling required on the host.

**Independent Test**: With Docker running and nothing else installed, run `docker compose up --build` from `backend/`, then call `GET /healthz` and `GET /readyz` and see both succeed.

**Acceptance Scenarios**:

1. **Given** Docker is running and no containers exist yet, **When** the developer runs `docker compose up --build` from `backend/`, **Then** a database container and an app container both start, and the app container does not start until the database reports healthy.
2. **Given** both containers are running, **When** the developer calls `GET /healthz`, **Then** it succeeds.
3. **Given** both containers are running, **When** the developer calls `GET /readyz`, **Then** it reports success, showing the app reached the database over the Docker network rather than the developer's own machine.
4. **Given** the app container is running, **When** the developer looks at the log files folder on their own machine, **Then** the app's daily log file is there and readable, without opening a shell inside the container.

---

### User Story 2 - Create the tables without installing anything on the host (Priority: P2)

A developer running the backend entirely through Docker wants to create the database tables (from feature 1c3) without needing Python or `uv` installed outside a container.

**Why this priority**: Useful and expected once the app runs in Docker, but secondary to the app itself coming up — a developer can always fall back to running migrations on the host as before.

**Independent Test**: With both containers running and the tables not yet created, run the migration command inside the app container and confirm the tables appear; confirm `/readyz` still reports success afterward.

**Acceptance Scenarios**:

1. **Given** the app and database containers are running, **When** the developer runs the upgrade command inside the running app container, **Then** the same three tables from feature 1c3 are created.
2. **Given** the tables were just created this way, **When** the developer calls `GET /readyz`, **Then** it still reports success.

---

### User Story 3 - Never bake a secret into the built image (Priority: P3)

Anyone building the app's image — a developer, or an automated process later — must not end up with their real database password, or any other local secret, stored inside that image, since an image can be copied, pushed, or inspected by people who should never see those values.

**Why this priority**: A safety guarantee that protects against an easy mistake, rather than something a user interacts with directly, so it ranks behind the app actually working.

**Independent Test**: Run the automated test suite offline and confirm one test fails if the file that excludes `.env` from the build is missing that exclusion, and passes when it is present.

**Acceptance Scenarios**:

1. **Given** the file that lists what to exclude from the image's build context, **When** the automated check runs, **Then** it confirms `.env` is excluded.
2. **Given** that exclusion is accidentally removed, **When** the automated check runs, **Then** it fails.

---

### Edge Cases

- What happens if a developer still prefers running the app directly with `uv run uvicorn` on their own machine, without Docker at all? This MUST keep working exactly as it did before this feature; Docker is an added way to run the app, not a replacement for the existing one.
- What happens to the database's address when the app runs inside Docker versus on the host? Inside Docker the app MUST reach the database at the database container's own address; the values in the developer's `.env` meant for running outside Docker (for example `POSTGRES_HOST=127.0.0.1`) MUST NOT be used for the containerized app, only for the app running directly on the host.
- What happens if the database container is still starting when `docker compose up --build` is run? The app container MUST wait and MUST NOT start until the database reports healthy, so the app never starts a run it would immediately fail.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST provide a way to build a runnable image of the app, defined in `backend/`.
- **FR-002**: Running the build-and-start command from `backend/` MUST start two containers: the existing database and a new one running the app.
- **FR-003**: The app container MUST NOT start running the app until the database container reports healthy.
- **FR-004**: Once both containers are running, `GET /healthz` MUST succeed.
- **FR-005**: Once both containers are running, `GET /readyz` MUST report success, demonstrating the app reached the database from inside Docker.
- **FR-006**: The containerized app MUST connect to the database using the database's address inside the Docker network, regardless of what host and port the developer's `.env` specifies for running outside Docker.
- **FR-007**: The app's published port MUST be reachable only from the developer's own machine, not from other machines on the network.
- **FR-008**: The app's log files MUST be written to a location on the host machine, so they can be read after the container stops without opening a shell inside it.
- **FR-009**: Running the app directly on the host (without Docker) MUST continue to work exactly as it did before this feature.
- **FR-010**: Building the app's image MUST NOT result in any of the developer's real secret values (for example, the database password from `.env`) being stored inside the built image.
- **FR-011**: The project MUST have one automated, offline check confirming that the file governing what is excluded from the image's build context excludes the `.env` file.
- **FR-012**: A developer MUST be able to create the database tables from feature 1c3 while both containers are running, using the same migration tool and commands already established, run inside the app container.
- **FR-013**: This feature MUST NOT add any new API route, login, any database table beyond those from feature 1c3, a production web-server setup, a reverse proxy, or a CI pipeline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer with only Docker installed can start the complete backend with a single command and confirm both health checks succeed, with no other tool installed on their machine.
- **SC-002**: The app container never attempts to start before the database reports healthy, in 100% of start attempts.
- **SC-003**: After stopping and restarting the containers, the database's data from before the restart is still present, and the app comes back up successfully.
- **SC-004**: A developer who prefers running the app directly on the host can do so with zero changes to that existing workflow.
- **SC-005**: 100% of checks on the image's build exclusions pass automatically, with no manual inspection of the built image required.
- **SC-006**: A developer can read the app's log output from their own machine's file system while the containerized app is running, without entering the container.

## Assumptions

- Docker and Docker Compose already work on the developer's machine, from feature 1c1; this feature only adds a second, app-running container alongside the existing database container.
- The app image is built from a slim Python 3.12 base with `uv` installed in the image, dependencies installed from `uv.lock` without the development-only packages, and the app started with `uvicorn app.main:app` listening on all interfaces inside the container on port 8000 — these are given directly by the task's origin node (BASE-6) and are not treated as open choices, the same way feature 1c3 treated its migration tool as settled.
- The app's shared log folder on the host is `backend/logs`, the same folder the app already writes its daily log files to when run outside Docker (its location follows the existing `LOG_DIR` setting).
- `GET /healthz` and `GET /readyz` already exist from earlier features (1a and 1c2); this feature does not change their behavior, only proves they work when the app runs inside Docker.
- Only one new Dockerfile and one new `.dockerignore` are added; no multi-stage build optimization, image hardening, or production deployment concerns are in scope.
