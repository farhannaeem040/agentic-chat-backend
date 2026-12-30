# Quickstart: Connection per role and database check

Run everything from `backend/`. Steps 2 to 6 need the local SQL Server and the two test logins.

1. **Tests**: `uv sync`, then `uv run pytest`. All pass, with SQL Server stopped or running.
2. **Settings**: fill in `ADMIN_DB_URL` and `USER_DB_URL` in `.env`, as in
   [the contract](./contracts/cxi-connection.md), with the logins `cxi_test_admin` and `cxi_test_user` and the
   host `localhost`.
3. **Both roles**:

   ```powershell
   uv run python -m scripts.check_cxi admin
   uv run python -m scripts.check_cxi user
   ```

   Expected each time: both databases answered.
4. **Refusals**: run it for `customer`: `CUSTOMER_DB_URL is not set.` Run it for `Admin`:
   `The role name is not valid.`
5. **A new role**, with no code change. This borrows the user login for this terminal only:

   ```powershell
   $env:MONITOR_DB_URL = (Get-Content .env | Where-Object { $_ -like "USER_DB_URL=*" }).Substring(12)
   uv run python -m scripts.check_cxi monitor
   Remove-Item Env:MONITOR_DB_URL
   ```

   Expected: both databases answered.
6. **The login decides**:

   ```powershell
   uv run python -c "from sqlalchemy import text; from app.db.cxi import get_cxi_engine; print(get_cxi_engine('user', 'CXI_SEM').connect().execute(text('SELECT COUNT(*) FROM rpt.VW_ATM_ESTATE_AGGR')).scalar())"
   ```

   Expected: a number. With `rpt.VW_UT02_ATM_MTH` in place of the view, SQL Server refuses it.
7. **A database problem**: set `$env:ADMIN_DB_URL = "mssql+pymssql://x:marker@localhost:59998"` and run the check
   for `admin`. Expected: both could not be reached, within 10 seconds, and no `marker` in the output.

   Then try a server that accepts the connection and stays silent. In a second terminal, start one that ends by
   itself after a minute:

   ```powershell
   uv run python -c "import socket, time; server = socket.create_server(('127.0.0.1', 59997)); time.sleep(60)"
   ```

   In the first terminal:

   ```powershell
   $env:ADMIN_DB_URL = "mssql+pymssql://x:marker@127.0.0.1:59997"
   Measure-Command { uv run python -m scripts.check_cxi admin | Out-Host }
   Remove-Item Env:ADMIN_DB_URL
   ```

   Expected: the same result, about 4 seconds for each database (FR-008).
8. **Docker image** (needs Docker): `docker compose build app`, then
   `docker compose run --rm --no-deps app python -c "import pymssql; print('ok')"`. Expected: `ok`.
