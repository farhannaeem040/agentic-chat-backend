# Phase 0 Research: Postgres in Docker

## Decision: fail-fast on a missing password via Compose's required-variable syntax, not a wrapper script

**Rationale**: Docker Compose supports `${VAR:?error message}` inside a `docker-compose.yml`
value: if `VAR` is unset or empty when Compose parses the file, Compose stops immediately and
prints the given message, before any container is created. Writing
`POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD in backend/.env}` satisfies FR-007
(a clear, specific message; no database ends up running) with no extra file, script or dependency
— exactly what "as simple as possible" calls for.

**Alternatives considered**: A shell wrapper script (`start-db.sh`/`.ps1`) that checks the
variable itself before calling `docker compose up` — rejected: it is another file to maintain, it
only protects the one entry point it wraps (someone could still run `docker compose up -d`
directly), and Compose's own substitution already covers every entry point for free.

## Decision: `backend/.env` is read automatically by Compose because `docker-compose.yml` sits next to it

**Rationale**: Docker Compose reads a file literally named `.env` in the same directory as the
compose file (or the directory `docker compose` is run from) without any extra configuration —
no `env_file:` key, no `--env-file` flag needed. Placing `docker-compose.yml` at `backend/` (next
to the existing `backend/.env`) means `docker compose up -d` run from `backend/` picks up
`POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD` the same file the app's own `Settings`
already reads, satisfying FR-006 (values come only from that file) with zero extra wiring.

**Alternatives considered**: An explicit `env_file:` entry pointing at `.env` — rejected as
redundant; Compose's automatic top-level `.env` lookup already does this, and naming it explicitly
would only make someone wonder whether the two differ (they don't).

## Decision: healthcheck uses `pg_isready`, the tool already inside the official Postgres image

**Rationale**: The official `postgres` image ships `pg_isready` (part of the PostgreSQL client
tools baked into the image). A healthcheck of
`test: ["CMD-SHELL", "pg_isready -U $POSTGRES_USER -d $POSTGRES_DB"]` satisfies FR-003 ("the
database MUST report its own health") with no new tool and no network call out of the container —
`docker compose ps` then shows `healthy`/`unhealthy` directly.

**Alternatives considered**: A `psql -c "select 1"` healthcheck — rejected: `pg_isready` is the
tool built for exactly this purpose (it checks the server accepts connections without needing
real credentials or opening a full session), and it's the one named in `docs/nodes` and in common
Compose examples for Postgres.

## Decision: a named volume (`pgdata`), not a bind mount, for persistence

**Rationale**: `pgdata:/var/lib/postgresql/data` satisfies FR-002 (data survives a restart) while
staying portable across the team's machines — a named volume is managed by Docker itself, with no
host path to get wrong on Windows vs. another OS. `docker compose down` (without `-v`) leaves the
volume, and therefore the data, intact; `docker compose down -v` is the documented way to delete
it on purpose, matching the spec's Edge Cases.

**Alternatives considered**: A bind mount to a local folder (e.g. `./pgdata`) — rejected: Postgres
on a bind-mounted Windows filesystem has known permission/performance issues inside Docker
Desktop, and a named volume is the standard, simpler recommendation for local Postgres-in-Docker
setups. (The pre-existing `pgdata/` entry in the repo's `.gitignore` is not needed by this plan's
named-volume approach and is left as-is — harmless, and not in scope to remove.)

## Decision: the port binds to `127.0.0.1:5432:5432`, not `5432:5432`

**Rationale**: FR-004 requires the database be reachable from the developer's own machine only,
not from other machines on the network. Binding the host side to `127.0.0.1` instead of all
interfaces (`0.0.0.0`, Compose's default for a bare `5432:5432`) keeps the database unreachable
from outside the developer's machine while still answering on `localhost:5432` exactly as the
spec's acceptance scenario describes.

**Alternatives considered**: `5432:5432` (binds all interfaces) — rejected: that is the less safe
default and conflicts with FR-004's explicit "local address only" requirement.

## Decision: `extra="ignore"` added directly to `Settings`' existing `SettingsConfigDict`

**Rationale**: `pydantic-settings`'s `BaseSettings` rejects unknown env/`.env` keys by default
(`extra="forbid"`), which is why adding `POSTGRES_DB`/`POSTGRES_USER`/`POSTGRES_PASSWORD` to the
same `backend/.env` the app already reads would otherwise break `Settings()` construction.
Setting `extra="ignore"` in the existing `model_config = SettingsConfigDict(env_file=".env")` call
is a single keyword addition, satisfies FR-011, and matches "as simple as possible."

**Alternatives considered**: Giving `Settings` three new optional fields for the Postgres values it
doesn't use yet — rejected: the spec and the user's instruction are explicit that the app does not
read these values in this feature (that's feature 1c2); adding unused fields now would be
speculative and violate Principle 8 (no layer the current task doesn't need).

## Decision: the one automated test builds `Settings` from a real temporary file, not `monkeypatch.setenv`

**Rationale**: The user's instruction is explicit: "write a temporary .env file ... build Settings
from that file." Using `tmp_path` plus `Settings(_env_file=<path>)` (the same `_env_file` override
pattern `test_config.py` already uses with `None`) exercises the actual `.env`-parsing code path,
not just environment-variable lookup, which is the part `extra="ignore"` actually affects.

**Alternatives considered**: `monkeypatch.setenv` for all four variables, then `Settings()` with
the default `env_file=".env"` — rejected: it would test env-var handling, which already worked
before this feature, instead of the `.env`-file parsing path the user explicitly asked to cover.

## Note: a shell variable can override .env

Docker Compose gives a variable exported in the shell (for example `$env:POSTGRES_PASSWORD` left over from an earlier session) priority over the same name in `backend/.env`. This feature does not guard against that: the documented steps use only the file, and the quickstart tells the developer to check `docker compose config` if the password seems wrong. Guarding against it would need a wrapper script, which Principle 8 (Simple And Readable) rules out for now.
