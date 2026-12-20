from pathlib import Path  # Path = builds the temporary .env file path, e.g. tmp_path / ".env"

import pytest  # pytest = provides monkeypatch, used to clear the real APP_ENV set by conftest.py
from app.core.config import Settings  # Settings = the class under test


def test_settings_loads_with_postgres_lines_present(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("APP_ENV", raising=False)  # removes the real APP_ENV=test set by conftest.py
    env_file = tmp_path / ".env"  # env_file = e.g. "C:\\...\\Temp\\pytest-.../.env"
    env_file.write_text(  # write_text = creates the temporary .env file with APP_ENV plus the three POSTGRES_* lines
        "APP_ENV=local\n"  # APP_ENV = "local", the app's own existing required setting
        "POSTGRES_DB=agentic_chat\n"  # POSTGRES_DB = required since feature 1c2; a real value here
        "POSTGRES_USER=agentic_chat\n"  # POSTGRES_USER = required since feature 1c2; a real value here
        "POSTGRES_PASSWORD=change-me\n"  # POSTGRES_PASSWORD = required since feature 1c2; a real value here
    )
    settings = Settings(_env_file=env_file)  # _env_file=env_file = build Settings from that temporary file only
    assert settings.app_env == "local"  # loading succeeded; the three POSTGRES_* lines caused no error
