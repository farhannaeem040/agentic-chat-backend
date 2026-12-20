# Research: App in Docker

## 1. Which `uv` version and image to copy into the app image

**Decision**: `COPY --from=ghcr.io/astral-sh/uv:0.13.4 /uv /bin/uv`, pinning the exact version installed on the
developer's machine (`uv --version` → `uv 0.13.4`).

**Rationale**: The user asked for the same version as their own machine, so a build on this machine behaves
the same way a local `uv sync`/`uv run` would. Astral publishes one container image per released version of
`uv` (evidenced by Renovate-bot update PRs referencing tags like `0.13.1`, `0.13.12`, `0.13.13`, and
variant-suffixed tags such as `0.13.12-debian-slim`); since `0.13.4` is itself a real, already-released version
(it is what `uv --version` reports locally), the bare `ghcr.io/astral-sh/uv:0.13.4` tag follows the same
per-release pattern and is expected to exist.

**Alternatives considered**: `uv:latest` (rejected — not reproducible, could silently change behavior between
builds); installing `uv` with `pip install uv` inside the image (rejected — slower, pulls in `pip`, and
duplicates a version the multi-stage `COPY --from=` pattern already gets for free in one line); a multi-stage
build with a separate builder stage (rejected — the user explicitly asked for no multi-stage build, and the
project's "simple first" rule favors the shorter single-stage form here).

**Fallback plan**: If `ghcr.io/astral-sh/uv:0.13.4` turns out not to exist at build time, use the nearest
`0.13.x` patch tag instead (for example `0.13.1` or `0.13.12`, whichever is closest and confirmed to exist) and
say so in the Dockerfile's comment on that line, per the user's own instruction.

## 2. What `.dockerignore` excludes

**Decision**: Exclude `.env`, `.env.*` (covers any future `.env.local`, `.env.prod`, etc.), `.env.example`,
`.venv`, `logs`, `__pycache__`, `.pytest_cache`, `tests`, `.git`, and `specs`.

**Rationale**: `.env` is the one file that can hold a real secret (the database password), so it must never
enter the build context at all — not even to be read and discarded, since a careless `COPY . .` could otherwise
copy it into an image layer. `.env.example` holds no secret, but the user asked to keep it out too "if
simpler," and excluding the whole `.env*` family with one pattern is simpler and harder to get wrong than
carving out an exception for one file. The others (`.venv`, `logs`, caches, `tests`, `.git`, `specs`) are never
needed at runtime and only slow the build and bloat the image.

**Alternatives considered**: Excluding only `.env` and allowing `.env.example` into the image (rejected —
adds a second pattern for no runtime benefit, and the user said to prefer the simpler option); relying on
`.gitignore` alone instead of a separate `.dockerignore` (rejected — Docker does not read `.gitignore`
automatically, and the two files serve different purposes even where their contents overlap).

## 3. How the `app` service gets the database's address inside Compose

**Decision**: `env_file: .env` on the `app` service (so every other setting — `APP_ENV`, `POSTGRES_DB`,
`POSTGRES_USER`, `POSTGRES_PASSWORD`, `LOG_DIR` — comes from the developer's existing file unchanged), then an
`environment:` block underneath setting `POSTGRES_HOST: db` and `POSTGRES_PORT: "5432"`, which Compose applies
on top of (and therefore override) the values `env_file` already loaded.

**Rationale**: `POSTGRES_HOST` and `POSTGRES_PORT` are the only two settings that must differ between "the app
running on the host" (where the database is reachable at `127.0.0.1:${POSTGRES_PORT}`, per 1c1/1c2) and "the
app running inside Compose" (where the database is reachable at its service name, `db`, on its container port,
`5432`, regardless of whatever port is published to the host). Every other setting is identical in both cases,
so maintaining a whole second `.env` file for the container would duplicate information that can drift out of
sync; overriding just the two values that must differ is the smaller, simpler change.

**Alternatives considered**: A second env file (for example `.env.docker`) with every value duplicated
(rejected — duplicates `POSTGRES_PASSWORD` and the rest across two files that could silently diverge);
hardcoding `db`/`5432` directly into application code instead of Compose config (rejected — would break the
app running on the host, where no service named `db` exists, and would bypass `Settings` entirely, the single
place the app already reads its configuration from).

## 4. How the `app` container waits for the database

**Decision**: `depends_on: db: condition: service_healthy` on the `app` service, reusing the `db` service's
existing `pg_isready` healthcheck from 1c1 as-is.

**Rationale**: The healthcheck already exists and already reports "healthy" only once PostgreSQL is actually
ready to accept connections; Compose's `condition: service_healthy` is the built-in mechanism for exactly this
"don't start until that other service is ready" requirement, so nothing new needs to be written or tested.

**Alternatives considered**: A custom wait-for-it shell script or retry loop inside the app's entrypoint
(rejected — reimplements what the existing healthcheck and `depends_on` condition already do, adding
complexity the "simple first" rule does not allow for); `restart: on-failure` with no `depends_on` at all
(rejected — the app would still attempt and fail its first connection, then rely on the container restarting,
which is noisier and slower than simply waiting for the signal that already exists).

## 5. How the app's logs reach the host

**Decision**: `volumes: - ./logs:/app/logs` on the `app` service — a bind mount from `backend/logs` on the
host to `/app/logs` inside the container, matching the app's existing default `LOG_DIR=logs` (a path relative
to the app's working directory, which is `/app` inside the container per the Dockerfile's `WORKDIR /app`).

**Rationale**: The app already writes one file per day under whatever `LOG_DIR` resolves to, unchanged by this
feature. A bind mount to the same relative folder name the app already uses means the daily log files simply
appear under `backend/logs` on the host exactly as they do when the app runs directly there — no new setting,
no code change, and the files are plain text, readable with any editor, the moment they're written, without
entering the container.

**Alternatives considered**: A named Docker volume (rejected — would need `docker cp` or a shell inside the
container to read the files, defeating FR-008's point of reading them from the host directly); writing logs
only to `docker logs` / stdout instead of files (rejected — this feature only changes how the app is packaged
and run, not its existing file-based logging behavior from earlier features, which already writes to `LOG_DIR`
and which routes like `/healthz` already rely on via `setup_logging`).
