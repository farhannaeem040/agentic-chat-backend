# Data Model: Connection per role and database check

No database table changes. `Settings` and `AgentState` do not change.

## `DatabaseCheck` (new dataclass, `backend/app/db/cxi.py`)

| Field | Type | Meaning |
|---|---|---|
| `database` | `str` | `CXI_PDM` or `CXI_SEM` |
| `answered` | `bool` | `True` when `SELECT 1` ran |

## `CxiConnectionError` (new exception)

Raised before any connection is tried. Its text is always safe to show.

| Cause | Example of the text |
|---|---|
| Badly written role | `The role name is not valid.` |
| Missing or empty setting | `MONITOR_DB_URL is not set.` |
| Unusable setting | `ADMIN_DB_URL is not a usable connection address.` |

## Functions

| Function | Does |
|---|---|
| `setting_name_for_role(role)` | `"monitor"` gives `"MONITOR_DB_URL"`. Refuses a badly written role. |
| `get_cxi_engine(role, database)` | Reads the setting and builds the connection for one database. Connects only when used. |
| `check_cxi_databases(role)` | Runs `SELECT 1` in both databases and returns two `DatabaseCheck` values. |

## Settings

| Setting | Rule |
|---|---|
| `<ROLE>_DB_URL` | Optional and secret. Role in capital letters. No other setting may end in `_DB_URL`. |

A role name starts with a small letter and holds only `a-z`, `0-9` and `_`.
