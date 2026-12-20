# Quickstart: App in Docker

## Prerequisites

- Docker Desktop running.
- `backend/.env` has real `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` values (from feature 1c2).
- The three tables from feature 1c3 may or may not already exist — step 4 below creates them if not.
- Run every command below from `backend/`.

## Automated checks (offline, no Docker needed)

```sh
uv run pytest
```

Expected: every existing test still passes, plus the one new to this feature:
- `backend/.dockerignore` exists and contains a line that is exactly `.env`.

## Manual check (Docker running)

1. **Stop any host-run app first**

   If `uv run uvicorn app.main:app --reload` (or similar) is already running on your machine, stop it —
   it listens on port 8000, the same port the container will publish.

2. **Build and start both containers**

   ```sh
   docker compose up --build
   ```

   Expected: the `db` service starts first; the `app` service waits until `db` reports healthy, then
   builds the image and starts. `docker compose ps` (in another terminal) shows both services running.

3. **Check the app answers**

   Open, or `curl`:
   - `http://127.0.0.1:8000/healthz` — expected: succeeds.
   - `http://127.0.0.1:8000/readyz` — expected: reports success, proving the app reached the database
     from inside Docker (at `db:5432`, not `127.0.0.1`).

4. **Create the tables inside the container**

   ```sh
   docker compose exec app uv run alembic upgrade head
   ```

   Expected: succeeds. If the tables already existed from a host run, this is a no-op, per 1c3's
   guarantee.

5. **Check the logs on the host**

   Look in `backend/logs` on your own machine (no need to enter the container). Expected: today's
   `app-YYYY-MM-DD.log` file is there and readable, containing the requests from steps 3–4.

6. **Stop the containers**

   ```sh
   docker compose down
   ```

   Expected: both containers stop; the database's data (and `backend/logs`' contents) remain, since
   `pgdata` is a named volume and `backend/logs` is a bind-mounted host folder.

7. **Confirm the host workflow still works**

   ```sh
   uv run uvicorn app.main:app --reload
   ```

   Expected: starts exactly as it did before this feature, reaching the database at
   `127.0.0.1:${POSTGRES_PORT}` as usual (not `db:5432`) — `GET /healthz` and `GET /readyz` both still
   succeed.

## If `docker compose up --build` fails

- Port 8000 already in use: stop whatever is using it (see step 1), including any previous `uv run uvicorn`.
- Build fails pulling `ghcr.io/astral-sh/uv:0.13.4`: confirm Docker Desktop has network access; if the exact
  tag is unavailable, the Dockerfile's comment on that line names the nearest `0.13.x` tag used instead.
- `app` never leaves "starting": check `docker compose ps` — if `db` never reports healthy, the problem is
  with the database container (see feature 1c1's troubleshooting), not with this feature's `app` service.

## Done when

- `uv run pytest` passes fully, offline.
- The seven manual steps above all match their expected outcomes, in order, against Docker Desktop.
