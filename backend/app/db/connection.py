# Workflow: called once by check.py (and by any later feature that needs the database), this
# module builds the one SQLAlchemy engine the app uses to reach PostgreSQL. Building the address
# with URL.create (never a formatted string) keeps special characters in the password safe, and
# creating the engine never opens a connection — SQLAlchemy engines connect lazily, only when
# something calls .connect() on them — so the app always starts even if the database is down.
# Returns: get_engine() returns a sqlalchemy.Engine; creating it has no network side effect.
# Sample input: a Settings instance, e.g. Settings(postgres_db="agentic_chat",
#               postgres_user="agentic_chat", postgres_password=SecretStr("change-me"),
#               postgres_host="localhost", postgres_port=5432)
# Sample output: an Engine whose URL renders as
#               "postgresql+psycopg://agentic_chat:***@localhost:5432/agentic_chat"
from sqlalchemy import URL, Engine, create_engine  # URL/Engine/create_engine = SQLAlchemy's own building blocks

from app.core.config import Settings  # Settings = holds the five postgres_* values this module reads


def get_engine(settings: Settings) -> Engine:
    # settings = e.g. Settings(postgres_host="localhost", postgres_port=5432, ...)
    address = URL.create(
        drivername="postgresql+psycopg",  # drivername = "postgresql+psycopg", the plain synchronous driver
        username=settings.postgres_user,  # username = e.g. "agentic_chat"
        password=settings.postgres_password.get_secret_value(),  # password = the real value, e.g. "change-me"
        host=settings.postgres_host,  # host = e.g. "localhost"
        port=settings.postgres_port,  # port = e.g. 5432
        database=settings.postgres_db,  # database = e.g. "agentic_chat"
    )  # address = a URL object; URL.create percent-encodes each part, so special characters stay safe
    engine = create_engine(
        address,  # address = the URL built above
        connect_args={"connect_timeout": 2},  # connect_timeout = 2, so a connection attempt gives up after 2s
    )  # engine = created immediately, with no network call — SQLAlchemy engines connect lazily
    return engine  # engine = handed back to the caller, e.g. check.py's database_is_up()
