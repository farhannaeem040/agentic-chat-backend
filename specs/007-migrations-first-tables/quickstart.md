# Quickstart: Migrations and first tables

## Prerequisites

- Docker Desktop running, with the project's `docker compose up -d` database container up (from feature 1c1).
- `backend/.env` has real `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` values matching the running container (from feature 1c2).
- Run every command below from `backend/`.

## Automated checks (offline, no Docker needed)

```sh
uv run pytest
```

Expected: every test passes, including the three new to this feature:
- models define exactly `threads`, `messages`, `runs` with the expected columns
- the migration file creates the same three table names
- the settings sync check: every `Settings` field's env var name appears in `.env.example`

## Manual check (Docker running)

1. **Create the tables**

   ```sh
   uv run alembic upgrade head
   ```

   Expected: command succeeds, no errors.

2. **List the tables**

   ```sh
   docker compose exec db psql -U <POSTGRES_USER> -d <POSTGRES_DB> -c "\dt"
   ```

   Expected: `threads`, `messages`, `runs` (and Alembic's own `alembic_version`) are listed.

3. **Upgrade again — idempotent**

   ```sh
   uv run alembic upgrade head
   ```

   Expected: command succeeds, output indicates nothing to do (already at `head`), no new tables, no error.

4. **Remove the tables**

   ```sh
   uv run alembic downgrade base
   ```

   Expected: command succeeds. Repeating step 2's `\dt` shows `threads`, `messages`, `runs` are gone.

5. **Recreate the tables**

   ```sh
   uv run alembic upgrade head
   ```

   Expected: command succeeds; `\dt` shows all three tables again, with no leftover data (the tables were just created empty).

## If `alembic upgrade head` fails

- Confirm the database container is running: `docker compose ps`.
- Confirm `backend/.env` has the same `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_PORT` the container was started with.
- The error will name the real problem (e.g. connection refused) — it will never print the password, since the connection is built the same way the app's own `/readyz` check builds it.

## Done when

- `uv run pytest` passes fully, offline.
- The five manual steps above all match their expected outcomes, in order, against the real Docker database.
