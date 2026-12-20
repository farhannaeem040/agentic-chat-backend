from pathlib import Path  # Path = builds the temporary .env file path, e.g. tmp_path / ".env"

import pytest  # pytest = provides monkeypatch and the raises() assertion helper used below
from app.core.config import Settings  # Settings = the class under test


def test_missing_app_env_names_app_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_ENV", raising=False)  # removes APP_ENV from the environment, e.g. unset
    with pytest.raises(Exception) as exc_info:  # exc_info = captures the error Settings() raises
        Settings(_env_file=None)  # _env_file=None = ignore any real .env file during this test
    assert "APP_ENV" in str(exc_info.value)  # the error text must name APP_ENV, e.g. "APP_ENV\n  Field required"


# REQUIRED_LINES = one line per required setting, used below to build a temporary .env file that
# holds every required value except the one each test case is checking
REQUIRED_LINES = {
    "APP_ENV": "APP_ENV=local\n",
    "POSTGRES_DB": "POSTGRES_DB=agentic_chat\n",
    "POSTGRES_USER": "POSTGRES_USER=agentic_chat\n",
    "POSTGRES_PASSWORD": "POSTGRES_PASSWORD=change-me\n",
}


@pytest.mark.parametrize(
    "missing_var",  # missing_var = the one required setting name each run leaves out
    ["POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD"],
)
def test_missing_postgres_setting_names_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing_var: str
) -> None:
    monkeypatch.delenv(missing_var, raising=False)  # removes conftest.py's fake value, e.g. POSTGRES_DB
    env_file = tmp_path / ".env"  # env_file = e.g. "C:\\...\\Temp\\pytest-.../.env"
    env_file.write_text(
        "".join(line for name, line in REQUIRED_LINES.items() if name != missing_var)
    )  # writes every required line except missing_var, e.g. APP_ENV + POSTGRES_USER + POSTGRES_PASSWORD
    with pytest.raises(Exception) as exc_info:  # exc_info = captures the error Settings() raises
        Settings(_env_file=env_file)  # _env_file=env_file = build Settings from that temporary file only
    assert missing_var in str(exc_info.value)  # the error text must name the specific missing setting
