# Workflow: the app builds one Settings() object at startup, reading values from the real
# environment first and then from a local .env file, and refuses to start if a required value
# is missing.
# Returns: a Settings instance holding the app's configuration for the life of the process.
# Sample input: environment variable APP_ENV=local (or a backend/.env file containing APP_ENV=local)
# Sample output: Settings(app_env="local")
from typing import Literal  # Literal = app_env may only be one of these three exact strings, e.g. "local"

from pydantic import Field  # Field = lets app_env require the env var name APP_ENV, not app_env, in errors
from pydantic_settings import BaseSettings, SettingsConfigDict  # BaseSettings = reads env vars + .env automatically


class Settings(BaseSettings):  # Settings = the one object holding all of the app's configuration
    model_config = SettingsConfigDict(
        env_file=".env",  # env_file = ".env", read if present, e.g. backend/.env
        extra="ignore",  # extra = "ignore", so e.g. POSTGRES_DB=agentic_chat in .env never raises
    )

    app_env: Literal["local", "test", "prod"] = Field(
        validation_alias="APP_ENV"  # validation_alias = "APP_ENV", so a missing-value error names APP_ENV
    )  # app_env = e.g. "local"; required, so building Settings() without it raises an error naming APP_ENV

    log_dir: str = Field(
        default="logs",  # default = "logs", used when LOG_DIR is not set
        validation_alias="LOG_DIR",  # validation_alias = "LOG_DIR", the env var name for this setting
    )  # log_dir = e.g. "logs" or "custom-logs"; optional, so a missing LOG_DIR never stops the app
