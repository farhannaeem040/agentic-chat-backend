# Research: Connection per role and database check

Each point marked "tested" was run on 2026-12-30 with the login `cxi_test_user` or `cxi_test_admin`, in
temporary environments. Nothing was installed in the project.

## Decision 1: The driver is `pymssql`

**Decision**: `uv add pymssql`. SQLAlchemy already supports it (`mssql+pymssql`).

**Rationale**: Tested on Windows and in `python:3.12-slim`, the base of our Docker image, with three drivers:

| Driver | Windows | Our Docker image | Extra packages |
|---|---|---|---|
| `pymssql` 2.6.0 | works | works, nothing to install | none |
| `pyodbc` 5.5.0 | works, uses the installed ODBC Driver 18 | fails: needs system packages from Microsoft | none |
| `mssql-python` 1.20.0 | works | fails: needs system packages | about 15 |

`pymssql` also returned decimals, dates and Arabic text correctly.

**To know**: Its licence is LGPL 2.1 or later. Using it as an installed package is normally fine, but a company
with licence rules should check. Only one file names the driver, so changing it later is a small job.

**Alternatives considered**: The other two, which would need changes to the Dockerfile.

## Decision 2: Always ask for encryption, and fix the protocol version

**Decision**: Connect with `encryption="require"`, `tds_version="7.4"` and `login_timeout=4`.

**Rationale**: Tested.
* By default the connection was **not** encrypted (`encrypt_option` was `FALSE`). With `require` it was.
* A server that accepts the connection and then says nothing took 13 seconds with only `login_timeout`. With
  the protocol version fixed it took 4.0.
* A stopped server, an address that never answers and a silent server all ended in about 4 seconds, on both
  systems. Two databases together stay under the 10 seconds of SC-005.

**Known limit**: The driver does not check who issued the server's certificate. The local one is self signed
and was accepted. The traffic is encrypted, but the app would not notice a false server. This must be
solved before `prod` uses a server across an untrusted network.

## Decision 3: The setting is one connection address

**Decision**: `ADMIN_DB_URL=mssql+pymssql://LOGIN:PASSWORD@HOST:1433`, without a database name. The code adds
`CXI_PDM` or `CXI_SEM`. A database name in the setting is ignored.

**Rationale**: SQLAlchemy reads this form itself, so there is no parsing of our own. One setting then reaches
both databases (FR-005). The host and port are used in place of a name such as `localhost\SQLEXPRESS`.

**Special characters**: `@ : / # ? % $` in the password are written as codes, for example `@` as `%40`. Tested: with an
unwritten `@`, SQLAlchemy takes part of the password as the host. So an address is refused as unusable when the
host contains `@`, or when the driver, login, password or host is missing. An uncoded `%` cannot be found this
way: `aa%bb` is accepted as a different password. The hint and the README mention it.

**Alternatives considered**: The .NET form (`Data Source=...;User ID=...`). It is familiar, but this driver
does not read it, so we would have to write a parser.

## Decision 4: Read a role's setting by name, outside `Settings`

**Decision**: Look for the name in the environment first, then in `backend/.env` with `dotenv_values()`. The
file is read each time and its values are not copied into the environment.

**Rationale**: `Settings` lists every field in the class, so a new role would need a code change, which FR-001
forbids. The order is the same as `Settings` uses. In Docker the values already arrive through `env_file`.
Tested: `dotenv_values()` reads quoted, unquoted and empty values, and gives an empty result when the file
does not exist. It is called with `interpolate=False`, so nothing in a password is replaced.

**What it changes**: `test_settings_sync.py` compares `.env.example` with `Settings`. It must leave out names
ending in `_DB_URL`, and check separately that `ADMIN_DB_URL` and `USER_DB_URL` are listed.

**Alternatives considered**: `extra="allow"` on `Settings` (it does not pick up unknown names from the
environment, so it would fail in Docker). One setting holding all roles as JSON (hard to write by hand).

## Decision 5: Fixed messages, never the driver's text

**Decision**: Catch every error at the connection and return only the database name and "could not be reached".
Errors about a setting are raised with `from None` and name only the setting.

**Rationale**: Tested. The driver's text holds the host and the login name, and a bad port appears in Python's
own error. The message adds the fixed hint in contracts/cxi-connection.md. A wrong password and a missing right give the same message.

**Alternatives considered**: Cleaning the driver's text (one missed form would leak).

## Decision 6: The check is a module run with `-m`

**Decision**: `uv run python -m scripts.check_cxi admin`, from `backend/`.

**Rationale**: The script needs `app.db.cxi`, and Python finds `app` only when it is started this way.
`make_token.py` can be started by its path because it imports nothing from the app.
