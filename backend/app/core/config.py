# Workflow: the app builds one Settings() object at startup, reading values from the real
# environment first and then from a local .env file, and refuses to start if a required value
# is missing.
# Returns: a Settings instance holding the app's configuration for the life of the process.
# Sample input: environment variable APP_ENV=local (or a backend/.env file containing APP_ENV=local)
# Sample output: Settings(app_env="local")
from typing import Literal  # Literal = app_env may only be one of these three exact strings, e.g. "local"

from pydantic import Field, SecretStr  # SecretStr = postgres_password's type; repr() never shows the real value
from pydantic_settings import BaseSettings, SettingsConfigDict  # BaseSettings = reads env vars + .env automatically


class Settings(BaseSettings):  # Settings = the one object holding all of the app's configuration
    model_config = SettingsConfigDict(
        env_file=".env",  # env_file = ".env", read if present, e.g. backend/.env
        extra="ignore",  # extra = "ignore", so e.g. POSTGRES_DB=agentic_chat in .env never raises
        hide_input_in_errors=True,  # hide_input_in_errors = True, so a startup error names the setting but shows no values
    )

    app_env: Literal["local", "test", "prod"] = Field(
        validation_alias="APP_ENV"  # validation_alias = "APP_ENV", so a missing-value error names APP_ENV
    )  # app_env = e.g. "local"; required, so building Settings() without it raises an error naming APP_ENV

    log_dir: str = Field(
        default="logs",  # default = "logs", used when LOG_DIR is not set
        validation_alias="LOG_DIR",  # validation_alias = "LOG_DIR", the env var name for this setting
    )  # log_dir = e.g. "logs" or "custom-logs"; optional, so a missing LOG_DIR never stops the app

    postgres_db: str = Field(
        validation_alias="POSTGRES_DB"  # validation_alias = "POSTGRES_DB", so a missing-value error names it
    )  # postgres_db = e.g. "agentic_chat"; required, so building Settings() without it raises an error

    postgres_user: str = Field(
        validation_alias="POSTGRES_USER"  # validation_alias = "POSTGRES_USER", so a missing-value error names it
    )  # postgres_user = e.g. "agentic_chat"; required, so building Settings() without it raises an error

    postgres_password: SecretStr = Field(
        validation_alias="POSTGRES_PASSWORD"  # validation_alias = "POSTGRES_PASSWORD", named if missing
    )  # postgres_password = e.g. SecretStr("change-me"); required; repr() always prints "**********"

    postgres_host: str = Field(
        default="localhost",  # default = "localhost", used when POSTGRES_HOST is not set
        validation_alias="POSTGRES_HOST",  # validation_alias = "POSTGRES_HOST", the env var name for this setting
    )  # postgres_host = e.g. "localhost"; optional, so a missing POSTGRES_HOST never stops the app

    postgres_port: int = Field(
        default=5432,  # default = 5432, the standard PostgreSQL port, used when POSTGRES_PORT is not set
        validation_alias="POSTGRES_PORT",  # validation_alias = "POSTGRES_PORT", the env var name for this setting
    )  # postgres_port = e.g. 5432 or 59999 in tests; optional, so a missing POSTGRES_PORT never stops the app

    jwt_public_key: str = Field(
        default="",  # default = "", because only prod needs it (app/gateway/keys.py checks it there)
        validation_alias="JWT_PUBLIC_KEY",  # validation_alias = "JWT_PUBLIC_KEY", the env var name for this setting
    )  # jwt_public_key = e.g. "-----BEGIN PUBLIC KEY-----\nMIIB...\n-----END PUBLIC KEY-----"

    rate_limit_per_minute: int = Field(
        default=20,  # default = 20, used when RATE_LIMIT_PER_MINUTE is not set
        ge=1,  # ge=1 -> building Settings() with RATE_LIMIT_PER_MINUTE=0 or less raises an error
        validation_alias="RATE_LIMIT_PER_MINUTE",  # validation_alias = "RATE_LIMIT_PER_MINUTE", the env var name
    )  # rate_limit_per_minute = e.g. 20; not a secret, so its value may be shown anywhere
