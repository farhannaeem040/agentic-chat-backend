import pytest  # pytest = provides monkeypatch and the raises() assertion helper used below
from app.core.config import Settings  # Settings = the class under test


def test_missing_app_env_names_app_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_ENV", raising=False)  # removes APP_ENV from the environment, e.g. unset
    with pytest.raises(Exception) as exc_info:  # exc_info = captures the error Settings() raises
        Settings(_env_file=None)  # _env_file=None = ignore any real .env file during this test
    assert "APP_ENV" in str(exc_info.value)  # the error text must name APP_ENV, e.g. "APP_ENV\n  Field required"
