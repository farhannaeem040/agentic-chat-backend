# Feature Specification: Connection per role and database check

**Feature Branch**: `018-role-connection`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Feature 4c, connection per role and database check. Roadmap row 4c, node file docs/nodes/17-query-data.md (SQL-1 to SQL-3). The role from the verified token picks its connection setting: admin uses ADMIN_DB_URL, user uses USER_DB_URL. Any other role gets no connection. One connection setting reaches both CXI databases on SQL Server, CXI_PDM and CXI_SEM. A check connects with that role's read only login and runs SELECT 1 in each database. A database that cannot be reached gives a plain error that names the database and never shows the connection string. What a role can see is decided by the rights of its login in SQL Server, not by rules in our code. The read only test logins cxi_test_admin and cxi_test_user already exist on the developer's computer. All automated tests stay offline. No question is answered from CXI data yet."

**Changed on 2026-12-30, after review**: roles are not limited to `admin` and `user`. The role name gives the
name of its setting, so a new role needs a login and a setting, and no code change. This replaces "any other
role gets no connection" in the input above.

**Rules delivered**: SQL-1 (CXI is only read), SQL-2 (the role picks the connection) and SQL-3 (errors name the database, never the connection string) in `docs/nodes/17-query-data.md`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Each role reaches CXI with its own login (Priority: P1)

The chat will answer from two CXI databases. What a person may see depends on their role, and SQL
Server enforces that through one read only login per role. This feature picks the right login for a
role and proves that it can open both databases.

**Why this priority**: This is the feature. Every later step that reads CXI data uses the connection
chosen here.

**Independent Test**: With both test logins set up, run the check for `admin` and then for `user`.
Confirm both databases answer each time, and that each role signed in with its own login.

**Acceptance Scenarios**:

1. **Given** `ADMIN_DB_URL` is filled in, **When** the check runs for `admin`, **Then** it signs in with
   the admin login and reports that `CXI_PDM` and `CXI_SEM` both answered.
2. **Given** `USER_DB_URL` is filled in, **When** the check runs for `user`, **Then** it signs in with
   the user login and reports that both databases answered.
3. **Given** both settings are filled in, **When** a connection is made for `user`, **Then** it can read
   the ATM estate data, and SQL Server itself refuses the transaction data.

---

### User Story 2 - A new role needs only a login and a setting (Priority: P2)

The owner will add roles later, for example `monitor`. Someone creates a read only login for it in SQL
Server, adds `MONITOR_DB_URL`, and restarts the app. No code changes.

**Why this priority**: Roles will grow, and a code change for each one is slow and easy to forget.

**Independent Test**: Add a setting for a role the code has never named, such as `monitor`. Confirm the
check uses it, with no change to the code.

**Acceptance Scenarios**:

1. **Given** `MONITOR_DB_URL` is filled in, **When** the check runs for `monitor`, **Then** it signs in with
   that login and reports both databases.
2. **Given** `MONITOR_DB_URL` does not exist, **When** a connection is asked for `monitor`, **Then** it is
   refused with a message naming `MONITOR_DB_URL`.

---

### User Story 3 - A role without a connection gets none (Priority: P3)

A role with no setting must get nothing, and must never fall back to the login of another role.

**Why this priority**: Falling back to another login would show someone data they have no right to see.

**Independent Test**: Ask for a connection for `customer` (which has no setting), for an empty role and for
`Admin`. Confirm each is refused and that no connection was tried.

**Acceptance Scenarios**:

1. **Given** there is no `CUSTOMER_DB_URL`, **When** a connection is asked for role `customer`, **Then** it
   is refused with a message naming `CUSTOMER_DB_URL`, and nothing connects.
2. **Given** `USER_DB_URL` is empty and `ADMIN_DB_URL` is filled in, **When** a connection is asked for
   `user`, **Then** it is refused with a message naming `USER_DB_URL`, and the admin login is not used.

---

### User Story 4 - A database problem is easy to find and gives nothing away (Priority: P4)

When a database cannot be opened, the developer needs to know which one. The message must not reveal
the server, login or password.

**Why this priority**: Two databases and two logins give several ways to fail. A message without a name
costs time, and one with the connection string leaks a password.

**Independent Test**: Make each database fail in turn. Confirm the message names that database, and that
the server, login and password appear in neither the message nor the logs.

**Acceptance Scenarios**:

1. **Given** the server is stopped, **When** the check runs, **Then** it reports both databases as not
   reachable, by name.
2. **Given** the login may open `CXI_SEM` but not `CXI_PDM`, **When** the check runs, **Then** it reports
   that `CXI_SEM` answered and `CXI_PDM` could not be reached.
3. **Given** the password is wrong, **When** the check runs, **Then** the message and the logs show no
   part of the connection string.

---

### Edge Cases

- **The role is written differently**, such as `Admin` or `admin ` with a space: it is refused. It is not
  corrected to `admin`.
- **The setting name is misspelled**, such as `MONTOR_DB_URL`: `monitor` is refused, and the message names
  the setting the app looked for.
- **The setting is not a usable connection string**: the message names the setting and does not show its
  value.
- **The server does not answer at all**: the check stops waiting after a few seconds and reports the
  database as not reachable.
- **One database fails**: the other one is still checked and reported.
- **The CXI databases are down when the app starts**: the app still starts, as it does today when its own
  database is down.
- **The password has special characters**: the connection still works when the setting is written as
  `backend/.env.example` explains.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The app MUST pick the CXI connection from the role alone. The setting name is the role in capital
  letters followed by `_DB_URL`: `admin` uses `ADMIN_DB_URL`, `user` uses `USER_DB_URL`, `monitor` uses
  `MONITOR_DB_URL`. The code MUST NOT hold a list of roles.
- **FR-002**: When a chat request needs a CXI connection, the role MUST be the one from the verified login
  token. It MUST NOT come from the message, the request body or the model. Nothing in the chat connects yet, so
  feature 10a delivers and tests this rule, when it adds the first connection from a chat request.
- **FR-003**: A role name MUST start with a small letter and hold only small letters, digits and underscores.
  Any other role, including an empty one, MUST be refused with a plain message, and no connection may be tried.
- **FR-004**: A role MUST never use the connection of another role, also when its own setting is empty or
  does not work.
- **FR-005**: One setting MUST reach both `CXI_PDM` and `CXI_SEM`.
- **FR-006**: The project MUST include a check that a developer runs by hand for one role. It MUST sign in
  with that role's login, run `SELECT 1` in each of the two databases, and report the result of each by
  name.
- **FR-007**: The check MUST test both databases even when the first one fails, and MUST clearly end as
  failed when either did not answer.
- **FR-008**: A database that does not answer MUST be reported as not reachable within 5 seconds.
- **FR-009**: A missing, empty or unusable setting MUST give a message that names the setting.
- **FR-010**: No message, log line or error, at any level, may contain the connection string or any part of
  it: server, login or password. This includes text that comes from the database driver.
- **FR-011**: The app MUST NOT write to the CXI databases, and MUST NOT create or change a login there.
- **FR-012**: The app MUST NOT hold rules about which regions, tables or rows a role may see in this
  feature. The rights of the login decide.
- **FR-013**: The app MUST start when any of these settings is missing or empty and when the CXI databases are down. The
  existing health and readiness replies MUST NOT change.
- **FR-014**: `ADMIN_DB_URL` and `USER_DB_URL` MUST be in `backend/.env.example`, with no real login or password,
  and with an explanation of how to add a role.
  The same names MUST be added to the developer's `backend/.env`. No other line there may change, and its
  values MUST NOT be displayed.
- **FR-015**: All automated tests MUST run offline with a fake connection, and MUST NOT use the values in the
  developer's `backend/.env`. The check against the real databases is run by hand.
- **FR-016**: The chat route MUST give the same replies as today.

### Key Entities

- **Role**: A name from the login token, such as `admin`, `user` or `monitor`. It decides the connection and
  nothing else here.
- **Connection setting**: One per role. It holds the server, login and password, so it is a secret.
- **CXI database**: `CXI_PDM` (detailed data) or `CXI_SEM` (reporting views). Only read, never written.
- **Check result**: For one role, the name of each database and whether it answered.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the developer's computer, one command per role shows that both databases answer, for
  `admin` and for `user`.
- **SC-002**: The `user` connection can read the ATM estate data, and is refused the transaction data in
  every attempt.
- **SC-003**: Every role without a filled in setting, and every badly written role name, is refused without a
  connection being tried.
- **SC-004**: For every kind of failure tested, the message names the right database or setting, and a
  search of the message and logs finds no server, login or password.
- **SC-005**: With the server stopped, the check ends within 10 seconds for both databases together.
- **SC-006**: The whole test suite passes offline, with no CXI database and no filled in connection setting.
- **SC-007**: A role the code has never named works after adding only its login and its setting.

## Assumptions

- The check is a command for the developer, like `make_token.py`, and not a new route. The developer names
  the role on the command line. Nothing in the chat uses the connection until feature 10a, and then the role
  comes from the token, which already reaches the chat (feature 4a).
- Adding a role means: create its login, add its setting to `backend/.env` and its empty name to
  `backend/.env.example`, and restart the app. No other setting may have a name ending in `_DB_URL`.
- Later features also need to know the role: which tools it may use (TOOL-5, feature 5a) and which objects it
  may read (SQL-4, feature 5d). Until a new role is listed there it can
  connect, but the chat cannot answer from CXI for it.
- An empty setting stops only that role, not the whole app, because nothing in the chat needs CXI yet.
  Whether `prod` must refuse to start without these settings is decided in feature 10a.
- The two test logins exist on the developer's computer (`backend/scripts/create_cxi_test_logins.sql`). The
  developer puts their connection strings in `backend/.env`.
- The rights of each login are set by a person in SQL Server. The app does not check that a login is read
  only. The scripts and the login's owner are responsible for that.
- `user` reads only the ATM estate data for now. Changing that is a change to the login, not to this feature.
- How the setting is written, and which driver is used, are decided in the plan. Any new package or driver
  must also work in the Docker image.
- Reaching a SQL Server on the developer's computer from inside Docker is out of scope.
- Out of scope: running a query from the model (10a), checking a query (9a), and describing the data (5d).
