# Contract: CXI connection and check

## Setting

```
ADMIN_DB_URL=mssql+pymssql://LOGIN:PASSWORD@HOST:1433
```

* One for each role. The name is the role in capital letters, then `_DB_URL`.
* No database name. The app adds `CXI_PDM` or `CXI_SEM`.
* These characters in the password are written as codes: `%` as `%25`, `@` as `%40`, `:` as `%3A`,
  `/` as `%2F`, `#` as `%23`, `?` as `%3F`, `$` as `%24`.

## Command (run from `backend/`)

```
uv run python -m scripts.check_cxi ROLE
```

| Case | Output | Exit code |
|---|---|---|
| Both answered | `CXI_PDM: answered` and `CXI_SEM: answered` | 0 |
| One failed | `CXI_PDM: could not be reached` and `CXI_SEM: answered`, then the hint | 1 |
| No setting | `MONITOR_DB_URL is not set.` | 1 |
| Unusable setting | `ADMIN_DB_URL is not a usable connection address.` | 1 |
| Badly written role | `The role name is not valid.` | 1 |

The hint: `Check that SQL Server is running, that the login and password are right (special characters in the
password are written as codes), and that the login may open the database.` It is printed as one line.

An uncoded `%` can change the password without an error, for example `aa%bb`. The only sign is
`could not be reached`.

No output or log holds the server, login or password.
