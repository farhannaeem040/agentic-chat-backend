# Quickstart: Postgres in Docker

## Prerequisites

- Features 1a, 1b, 1b2 and 1b3 are already built.
- Docker Desktop (or another Docker Compose) is installed and running.
- From `backend/`.

## What's new

1. `backend/docker-compose.yml` starts a single PostgreSQL 16 database (`db`), nothing else. The
   app is **not** in Docker yet — it keeps running with `uv run`.
2. The database name, user and password come only from `backend/.env`; Compose reads that file
   automatically because it sits next to `docker-compose.yml`.
3. Data survives stopping and restarting the database (a named volume). The database is reachable
   on `localhost:5432` from this machine only (or on `POSTGRES_PORT` from `backend/.env`, if you set it because 5432 is already used).
4. Starting the database with `POSTGRES_PASSWORD` missing or empty fails immediately with a
   message naming the setting — no database ends up running.
5. The app's own settings still load fine with the three new lines present in the same file, even
   though the app doesn't use them yet.

## Set up your local `.env`

From `backend/`:

```powershell
Copy-Item .env.example .env
```

Open `backend/.env` and fill in real values for `POSTGRES_DB`, `POSTGRES_USER` and
`POSTGRES_PASSWORD` (alongside the existing `APP_ENV`), for example:

```text
APP_ENV=local
POSTGRES_DB=agentic_chat
POSTGRES_USER=agentic_chat
POSTGRES_PASSWORD=change-me
```

## Start the database

From `backend/`:

```powershell
docker compose up -d
docker compose ps
```

`docker compose ps` shows the `db` service as `healthy` once PostgreSQL is ready to accept
connections (SC-001).

## Check the database accepts a connection

```powershell
docker compose exec db psql -U <user> -d <db> -c "select 1"
```

Replace `<user>` and `<db>` with the `POSTGRES_USER`/`POSTGRES_DB` values from your `.env`. A
single row with `1` confirms the connection works.

## Confirm data survives a restart

```powershell
docker compose down
docker compose up -d
docker compose exec db psql -U <user> -d <db> -c "select 1"
```

The database answers again immediately — the named volume (`pgdata`) was never removed, so any
data already stored is still there (SC-002).

## Confirm Compose refuses to start with no password

In `backend/.env`, comment out or clear `POSTGRES_PASSWORD`, then:

```powershell
docker compose up -d
```

Compose fails immediately with a message naming `POSTGRES_PASSWORD`, and `docker compose ps`
shows no running `db` container (SC-003). Restore the real value in `.env` afterwards.

## Confirm the app still starts

From `backend/`, with `APP_ENV` set and the three `POSTGRES_*` lines present in `.env`:

```powershell
uv run pytest
```

All existing tests pass, plus the new `test_settings_extra.py`, which builds `Settings` from a
temporary `.env` file holding `APP_ENV` and the three `POSTGRES_*` lines and confirms it loads
without error (SC-004).

## Stop the database

```powershell
docker compose down
```

The container stops; the `pgdata` volume (and its data) stays. Only run `docker compose down -v`
if you want to delete the data on purpose.

## Done when

- [ ] `docker compose up -d` brings `db` to `healthy` within a few seconds
- [ ] `docker compose exec db psql -U <user> -d <db> -c "select 1"` returns a row
- [ ] Data survives a `docker compose down` / `docker compose up -d` cycle
- [ ] `docker compose up -d` with `POSTGRES_PASSWORD` missing fails with a message naming it, and
      no `db` container ends up running
- [ ] `uv run pytest` passes, including the new `test_settings_extra.py`

## If the password seems wrong

Compose lets a variable exported in your shell override the same name in `backend/.env`. If you ever ran `$env:POSTGRES_PASSWORD = "..."` in this terminal, clear it with `Remove-Item Env:POSTGRES_PASSWORD`, then run `docker compose config` from `backend/` to see the values Compose will really use.

## Changing the password later

`POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD` are only used by the official `postgres`
image the first time it initializes the `pgdata` volume. Editing `backend/.env` and running
`docker compose up -d` again does **not** change an already-initialized database's password — the
existing volume is reused as-is. To actually apply a new value, delete the data on purpose first:
`docker compose down -v`, then `docker compose up -d` to initialize a fresh volume with the new
`.env` values.
