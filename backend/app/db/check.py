# Workflow: the GET /readyz route (app/api/ready.py) calls database_is_up(), the only function it
# needs from this folder. It builds Settings and an engine fresh each call, opens one connection,
# and runs a trivial query. Any failure — connection refused, timed out, wrong password, anything —
# is caught broadly, logged as only the exception's class name (never its text, which could name a
# host, a user or embed a password), and turned into False, so the route never sees a raw exception.
# Returns: database_is_up() returns True if the database answered, False otherwise. Never raises.
# Sample input: no arguments.
# Sample output: True (database reachable) or False (database unreachable or misconfigured).
from sqlalchemy import text  # text = wraps the raw "select 1" string for SQLAlchemy's execute()

from app.core.config import Settings  # Settings = read fresh each call, e.g. Settings(postgres_db=...)
from app.core.logging import log_database_not_ready  # log_database_not_ready = the one allowed error-log call
from app.db.connection import get_engine  # get_engine = builds the (non-connecting) engine for Settings


def database_is_up() -> bool:
    try:
        settings = Settings()  # settings = e.g. Settings(postgres_host="localhost", postgres_port=5432, ...)
        engine = get_engine(settings)  # engine = created fresh; still no network call yet
        with engine.connect() as connection:  # connection = opens here; this is the one network call
            connection.execute(text("select 1"))  # runs the trivial query; raises if the database can't answer
        return True  # True = the database answered within the 2-second connect_timeout
    except Exception as error:  # error = e.g. OperationalError (closed port, wrong password, timeout, ...)
        log_database_not_ready(type(error).__name__)  # logs only the class name, e.g. "OperationalError"
        return False  # False = the database did not answer; the caller never sees the raw exception
