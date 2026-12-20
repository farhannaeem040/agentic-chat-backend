from logging.config import fileConfig  # fileConfig = sets up Python logging from alembic.ini's [loggers] section

from alembic import context  # context = Alembic's own module; context.config/context.configure() come from here

from app.core.config import Settings  # Settings = the same settings class the running app itself uses
from app.db.connection import get_engine  # get_engine = the same function app/db/check.py already uses to connect
from app.db.models import Base  # Base = the one declarative base; Base.metadata lists threads/messages/runs

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config  # config = alembic.ini's settings; its sqlalchemy.url is left empty on purpose (FR-005)

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)  # fileConfig = reads alembic.ini's own [loggers]/[handlers] sections

# target_metadata = Base.metadata, so Alembic's autogenerate (used once, by hand, for T006's first draft)
# and the online run below both compare the real database against Thread/Message/Run, not an empty schema.
target_metadata = Base.metadata  # target_metadata = {"threads": Table(...), "messages": Table(...), "runs": Table(...)}


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    settings = Settings()  # settings = e.g. Settings(postgres_db="agentic_chat", postgres_host="localhost", ...)
    engine = get_engine(settings)  # engine = built the same way app/db/check.py builds it; no file holds the URL
    url = engine.url  # url = the sqlalchemy.engine.URL object; its render_as_string() masks the password with ***
    context.configure(
        url=url,  # url = the engine's own URL object, built from Settings, never from alembic.ini
        target_metadata=target_metadata,  # target_metadata = Base.metadata (threads, messages, runs)
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    settings = Settings()  # settings = read fresh from backend/.env, e.g. POSTGRES_PASSWORD=change-me
    connectable = get_engine(settings)  # connectable = the app's own Engine; connecting happens only on .connect()

    with connectable.connect() as connection:  # connection = the one network call, same as app/db/check.py's
        context.configure(
            connection=connection, target_metadata=target_metadata  # target_metadata = Base.metadata
        )

        with context.begin_transaction():
            context.run_migrations()  # run_migrations = applies upgrade()/downgrade() against this connection


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
