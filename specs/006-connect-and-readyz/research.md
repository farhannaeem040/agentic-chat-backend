# Research: Connect and readyz

## 1. Building the connection address

**Decision**: Build the address with SQLAlchemy's `sqlalchemy.engine.URL.create(drivername="postgresql+psycopg", username=..., password=..., host=..., port=..., database=...)`, never by formatting or concatenating a string.

**Rationale**: `URL.create` percent-encodes each component itself, so a password containing `@`, `:`, `/` or `%` still produces a valid address. String concatenation (e.g. an f-string) would silently build a broken or wrong address for exactly those passwords, and is also an injection-shaped pattern the user explicitly ruled out.

**Alternatives considered**: An f-string template (`f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db}"`) — rejected per the user's explicit instruction and the special-character problem above. A `.env`-stored full URL instead of five separate settings — rejected because the spec (FR-001/FR-002) requires five named, individually-required/optional settings, matching how `APP_ENV` already works.

## 2. The SQLAlchemy engine must not connect when created

**Decision**: `create_engine(url, connect_args={"connect_timeout": 2})` is called once in `connection.py` and returns immediately; SQLAlchemy engines are lazy by design — no network I/O happens until something calls `.connect()` on it.

**Rationale**: FR-008 requires the app to start successfully even when the database is unreachable. SQLAlchemy's documented behavior already satisfies this (engine creation never opens a connection), so no extra guard code is needed — just don't call `.connect()` at import time.

**Alternatives considered**: Connecting eagerly at startup to "fail fast" — rejected, it directly contradicts FR-008 and the spec's User Story 1 (the app must stay up while only the database is down).

## 3. The 2-second timeout

**Decision**: Pass `connect_args={"connect_timeout": 2}` to `psycopg` through SQLAlchemy, so the underlying TCP/libpq connection attempt itself gives up after 2 seconds. `database_is_up()` does not add its own separate timer.

**Rationale**: `connect_timeout` is psycopg's own documented connection-establishment timeout; relying on it is simpler than wrapping the call in `asyncio.wait_for` or a thread-based watchdog, and it already measures the right thing (FR-006 cares about the connection attempt, not query execution time, since the query itself is trivial).

**Alternatives considered**: A manual timeout wrapper around `database_is_up()` — rejected as unnecessary complexity; psycopg's own `connect_timeout` already produces a bounded failure.

## 4. What `database_is_up()` catches and logs

**Decision**: `database_is_up()` wraps the connect-and-query attempt in `except Exception as error:`, then calls one new helper in `app/core/logging.py`, `log_database_not_ready(error_class: str)`, passing only `type(error).__name__` (e.g. `"OperationalError"`), and returns `False`. It returns `True` only when `select 1` executes without raising. The helper writes the fixed line `"database not ready: <error_class>"` at WARNING level with an empty `request_id`. Its one parameter is an error class name, so it has no slot for message text, a prompt, a tool argument, or an error message.

**Rationale**: Feature 1b2 (FR-003) requires every log line to go through the logging module's helpers, so the no-leak rule lives in one file. Calling `logger.warning(...)` directly from `check.py` would create a second place where a log line is written, and a precedent for logging free text. A second narrow helper keeps the rule in one place, and the fixed message plus one class name parameter keeps the password, host and user out of the line (an exception's text can contain them).

**Alternatives considered**: Calling `logger.warning(...)` directly from `check.py` (the first draft of this plan) is rejected for the reason above. A general `log_error(message: str)` helper is rejected because a free text parameter is exactly the leak slot the rule forbids. Catching specific exception types instead of bare `Exception` is rejected; a broad catch is what makes a wrong password, a closed port and a timeout all return `False`.

## 5. Why `SecretStr` for the password

**Decision**: `postgres_password: SecretStr` in `Settings`.

**Rationale**: `SecretStr`'s `repr()`/`str()` always prints `**********`, so an accidental `print(settings)`, an unhandled exception's traceback, or a future debug log line can never leak the value by accident. The real value is only recovered by calling `.get_secret_value()`, which `connection.py` does once, right where `URL.create` needs it.

**Alternatives considered**: A plain `str` field — rejected; it offers no protection against accidental exposure through `repr()`, which `SecretStr` provides for free and which directly supports FR-009.

## 6. Why `POSTGRES_PORT=59999` in tests, not mocking

**Decision**: `conftest.py` sets `POSTGRES_PORT=59999` (a port nothing listens on) alongside fake `POSTGRES_DB`/`POSTGRES_USER`/`POSTGRES_PASSWORD`, before any test module import — the same pattern already used for `APP_ENV`/`LOG_DIR`.

**Rationale**: A closed local port makes `database_is_up()` fail for a real, unmocked reason (connection refused) within milliseconds, well inside the 2-second budget, with zero network dependency and zero Docker dependency — satisfying Constitution Principle 6 (Free, Repeatable Tests) and the spec's explicit test requirement ("proves /readyz returns 503 when nothing is listening on the database port").

**Alternatives considered**: Mocking `database_is_up()` or the SQLAlchemy engine — rejected; it would prove the route wires a mock correctly, not that a real, unreachable database produces a 503, which is the actual behavior FR-006 requires.
