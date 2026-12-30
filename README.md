# agentic-chat-backend

A backend only chat server that will answer questions about ATMs from the CXI databases, with text, charts and tables. Every request is planned, then run step by step with permission checks, failure handling and a final output check. Python, FastAPI and LangGraph, with packages managed by uv.

The design is in `docs/overview.md`. The order of work is in `docs/roadmap.md`. The current state is in `docs/status.md`.

## Quick start

You need Python 3.12 or newer and [uv](https://docs.astral.sh/uv/) installed.

1. Open a terminal in the `backend` folder.
2. Install the packages:
   ```
   uv sync
   ```
3. Copy `.env.example` to `.env`. It is read automatically and is git-ignored:
   ```
   copy .env.example .env
   ```
   Then fill in `POSTGRES_PASSWORD`. The comments in the file explain each setting. The app does not
   start if `APP_ENV`, `POSTGRES_DB`, `POSTGRES_USER` or `POSTGRES_PASSWORD` is missing. When `APP_ENV`
   is `prod` it also needs `JWT_PUBLIC_KEY`, the login service's public key.
4. Start the app:
   ```
   uv run uvicorn app.main:app --reload
   ```
5. Open `http://localhost:8000/healthz` in a browser. You should see:
   ```
   {"status": "ok"}
   ```
6. Stop the app with `Ctrl+C`.

## Run the tests

From the `backend` folder:

```
uv run pytest
```

## Connect to the CXI databases

The app reads two databases on SQL Server, `CXI_PDM` and `CXI_SEM`. Each role in the login token has its
own read only login, and the rights of that login decide what the role can see. The app starts without
these settings. Nothing in the chat uses them yet.

1. Create the logins once in SQL Server. For your own computer, run
   `backend/scripts/create_cxi_test_logins.sql`.
2. Fill in the settings in `backend/.env`, without a database name:
   ```
   ADMIN_DB_URL=mssql+pymssql://LOGIN:PASSWORD@HOST:1433
   USER_DB_URL=mssql+pymssql://LOGIN:PASSWORD@HOST:1433
   ```
   Write these characters in the password as codes: `%` as `%25`, `@` as `%40`, `:` as `%3A`, `/` as `%2F`,
   `#` as `%23`, `?` as `%3F`, `$` as `%24`. An uncoded `%` can change the password without an error.
3. Check one role, from the `backend` folder:
   ```
   uv run python -m scripts.check_cxi admin
   ```
   Both databases should say `answered`.

To add a role, for example `monitor`: create its read only login in SQL Server, add `MONITOR_DB_URL` to
`.env` with its value and to `.env.example` without one, and restart the app. The name is the role in
capital letters, then `_DB_URL`. No code changes.

## Database migrations

You need Docker running and the packages installed (`uv sync`).

1. Start PostgreSQL only (from the `backend` folder):
   ```
   docker compose up -d db
   ```
2. Create the tables:
   ```
   uv run alembic upgrade head
   ```
   Running this again when already at head does nothing — it is safe to repeat.
3. To remove the tables:
   ```
   uv run alembic downgrade base
   ```

The database address is built from the same settings as the app; the password is never written to
`alembic.ini`. See `specs/007-migrations-first-tables/quickstart.md` for the full manual check,
including listing the tables with `psql`.

## Run everything in Docker

This starts the app and the database together, in containers. You do not need Python or `uv`
installed for this — only Docker.

1. Make sure Docker Desktop is running.
2. If the app is already running on your computer (not in Docker), stop it first with `Ctrl+C`. It
   uses the same port (8000) that Docker will use.
3. Open a terminal in the `backend` folder.
4. Build and start both containers:
   ```
   docker compose up --build
   ```
   The first time, this takes a minute or two. Wait until you see the app's log lines appear.
5. Open `http://localhost:8000/healthz` in a browser. You should see:
   ```
   {"status": "ok"}
   ```
6. Open `http://localhost:8000/readyz` too. It should also say `{"status": "ok"}` — this means the
   app, running in its own container, could reach the database in its container.
7. The tables (from [Database migrations](#database-migrations)) are not created by this command on
   their own. Create them, inside the running container, with:
   ```
   docker compose exec app alembic upgrade head
   ```
8. The app's log files still appear on your computer, in `backend/logs`, exactly as before — you
   do not need to look inside the container to read them.
9. When you are done, stop both containers:
   ```
   docker compose down
   ```
   Your data stays saved. Running `docker compose up --build` again brings it all back.

You can still run the app the plain way (`uv run uvicorn app.main:app --reload`, from
[Quick start](#quick-start)) at any time — this Docker way is just a second option, for when you
want everything (app and database) running in containers, with nothing installed on your machine.

## Debug in VS Code

The project includes a debug setup in `.vscode/launch.json`. That folder is ignored by git, so on a new machine create the file again from the example at the end of this section.

1. Open the repo root (`agentic-chat-backend`) as the VS Code folder, not `backend`. The debug setup uses `${workspaceFolder}/backend`.
2. Install the Python extension in VS Code.
3. Install the packages with `uv sync` in the `backend` folder.
4. Press `Ctrl+Shift+P`, choose **Python: Select Interpreter**, then pick `backend\.venv\Scripts\python.exe`.
5. Open `backend/app/api/health.py` and click in the gutter beside a line to set a breakpoint (a red dot).
6. Press `F5`, or open **Run and Debug** (`Ctrl+Shift+D`) and click the green arrow beside "Debug API (uvicorn)".
7. Open `http://localhost:8000/healthz` in a browser. VS Code stops on your breakpoint.
   * `F10` steps over a line.
   * `F11` steps into a function.
   * `F5` continues.
8. Stop with `Shift+F5`.

The debug setup does not use `--reload`, because reload starts a second process and breakpoints then behave unreliably.

### Debug a test

1. Press `Ctrl+Shift+P`, choose **Python: Configure Tests**, then pick pytest and the `backend/tests` folder.
2. Open the Testing panel and click the bug icon beside a test to run it with breakpoints.

### If something fails

* "No module named uvicorn": the wrong interpreter is selected. Repeat step 4.
* "Could not import app.main": the folder is not the repo root, or `cwd` in `launch.json` was changed.
* Port 8000 is already in use: close any other uvicorn terminal that is still running.
* A `ValidationError` naming `APP_ENV`: `APP_ENV` is not set, or not one of `local`, `test`, `prod`.
  Fix `launch.json`'s `env` block (or your terminal's `$env:APP_ENV`).

### The `launch.json` file

```jsonc
{
  "version": "0.2.0",
  "configurations": [
    {
      // Name shown in the Run and Debug dropdown
      "name": "Debug API (uvicorn)",
      "type": "debugpy",
      "request": "launch",
      // Same as: uvicorn app.main:app
      "module": "uvicorn",
      "args": ["app.main:app", "--port", "8000"],
      // Run from backend/ so "app.main" and the .env file are found
      "cwd": "${workspaceFolder}/backend",
      // APP_ENV is required; must be "local", "test" or "prod" — the app fails to start without it
      "env": { "APP_ENV": "local" },
      // Show app output in the Debug Console
      "console": "integratedTerminal"
    }
  ]
}
```

The other settings come from `backend/.env`. A missing or misspelled `APP_ENV` stops the app at
startup with an error naming it. There is no `LOG_LEVEL` setting: the app logs at `DEBUG` level when
`APP_ENV` is `local` or `test`, and at `INFO` level when it is `prod`. The `DEBUG` lines include the
chat message text.

## The chat route

`POST /api/v1/chat` takes `{"message": "..."}` and needs an `Authorization: Bearer <token>` header.
The token carries the user id, name, role and optional language. Each user may make 20 requests a
minute (`RATE_LIMIT_PER_MINUTE`). For now every reply is `{"reply": "Not built yet"}`, because the
graph's nodes are still empty. What comes next is in `docs/roadmap.md`.

Tokens are signed with RS256. To call the route by hand, start the app with `APP_ENV=local`, then run
this in a second terminal, from the `backend` folder:

```powershell
$token = uv run python scripts/make_token.py
$body = '{"message": "Which regions had the highest decline rate in July 2026? Show me a chart."}'
Invoke-RestMethod http://127.0.0.1:8000/api/v1/chat -Method Post -ContentType application/json -Headers @{Authorization = "Bearer $token"} -Body $body
```

The token lasts 60 minutes, or until the app restarts, because a local start makes a new key pair. The
script also takes `--user-id`, `--name`, `--role` and `--language`. It works for the app started with
`uv run`, not for the app inside Docker.
