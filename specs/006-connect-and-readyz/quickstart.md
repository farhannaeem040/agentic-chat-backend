# Quickstart: Connect and readyz

## Prerequisites

- Feature 1c1 (Postgres in Docker) already set up: `backend/.env` filled in, Docker Desktop running.
- From `backend/`: `uv sync` (picks up the two new packages this feature adds: `sqlalchemy`, `psycopg[binary]`).

## Automated checks (no Docker needed)

```powershell
cd backend
uv run pytest
```

All tests, including the new ones, run offline. `POSTGRES_PORT` is pointed at a closed port (`59999`) in `conftest.py`, so `GET /readyz` exercises its "database unreachable" path with no container running, and a missing `POSTGRES_PASSWORD` is proven to stop `Settings` by name, the same way a missing `APP_ENV` already does.

## Manual check: a real database going up and down

1. Start the database (from `backend/`):

   ```powershell
   docker compose up -d
   ```

2. Start the app in another terminal (from `backend/`):

   ```powershell
   uv run uvicorn app.main:app --reload
   ```

3. Confirm the app sees the database:

   ```powershell
   curl http://localhost:8000/readyz
   ```

   Expected: `200` and `{"status": "ok"}`.

4. Stop only the database, without stopping the app:

   ```powershell
   docker compose stop
   ```

5. Request `/readyz` again:

   ```powershell
   curl http://localhost:8000/readyz
   ```

   Expected: `503` and `{"status": "database unavailable"}`, returned within about 2 seconds — not a long hang, and not a crash of the app itself.

6. Confirm `/healthz` is unaffected the whole time:

   ```powershell
   curl http://localhost:8000/healthz
   ```

   Expected: `200` and `{"status": "ok"}`, before, during, and after the database is stopped.

7. Bring the database back:

   ```powershell
   docker compose start
   ```

8. Request `/readyz` one more time:

   ```powershell
   curl http://localhost:8000/readyz
   ```

   Expected: back to `200` and `{"status": "ok"}` — no app restart needed.

9. Stop the database when done:

   ```powershell
   docker compose down
   ```

## If Settings refuses to start

If `uv run uvicorn app.main:app --reload` fails immediately naming `POSTGRES_DB`, `POSTGRES_USER` or `POSTGRES_PASSWORD`, one of those three lines is missing or empty in `backend/.env` — fill it in (see `specs/005-postgres-docker/quickstart.md` for how `backend/.env` is set up). `POSTGRES_HOST` and `POSTGRES_PORT` are optional and default to `localhost` and `5432`.

## Done when

- `uv run pytest` passes fully, offline, with no Docker running.
- The nine-step manual walkthrough above matches its expected results at every step.
