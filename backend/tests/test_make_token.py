# Workflow: proves scripts/make_token.py (feature 4b) offline. The script's key path is replaced with a
# temporary file, so the real key file is never read or written.
# Returns: nothing; pytest reports pass/fail.
# Sample input: make_token.main([])
# Sample output: exit code 0, and one token on the normal output that read_token() accepts
import datetime  # datetime = checks the token's expiry time
from pathlib import Path  # Path = the type of tmp_path

import jwt  # jwt = PyJWT; reads the token's "exp" claim
import pytest  # pytest = fixtures: monkeypatch, tmp_path, capsys

from app.core.config import Settings  # Settings = built by hand below, for APP_ENV=local
from app.gateway import keys  # keys = the app's side: it writes the key file
from app.gateway.token import TokenResult, read_token  # read_token = proves the app accepts the token
from scripts import make_token  # make_token = the script under test


@pytest.fixture
def local_app(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # does what a local start does, but with a temporary key file
    monkeypatch.setattr(keys, "_keys", keys.current_keys())  # pytest puts the shared pair back afterward
    monkeypatch.setattr(make_token, "KEY_FILE", tmp_path / "key.pem")  # the script reads the temporary file
    keys.setup_keys(Settings(_env_file=None, APP_ENV="local"), tmp_path / "key.pem")


def test_script_and_app_use_the_same_key_file() -> None:
    assert make_token.KEY_FILE == keys.KEY_FILE  # the path is written in both files, so they must agree


def test_default_token_is_accepted(local_app: None, capsys: pytest.CaptureFixture) -> None:
    assert make_token.main([]) == 0
    token = capsys.readouterr().out.strip()  # token = everything the script printed
    assert read_token(token) == TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="en")

    exp = jwt.decode(token, options={"verify_signature": False})["exp"]  # exp = e.g. 1798625124
    seconds_left = exp - datetime.datetime.now(datetime.timezone.utc).timestamp()
    assert 3540 < seconds_left <= 3600  # lasts 60 minutes, less the moment this test took


def test_all_options_reach_the_token(local_app: None, capsys: pytest.CaptureFixture) -> None:
    options = ["--user-id", "cus_9999", "--name", "Omar Ali", "--role", "admin", "--language", "ar"]
    assert make_token.main(options) == 0
    token = capsys.readouterr().out.strip()
    assert read_token(token) == TokenResult(user_id="cus_9999", role="admin", user_name="Omar Ali", language="ar")


def test_missing_key_file_gives_a_plain_message(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(make_token, "KEY_FILE", tmp_path / "missing.pem")  # this file does not exist
    assert make_token.main([]) == 1  # 1 = failed
    output = capsys.readouterr()
    assert output.out == ""  # no token
    assert output.err.strip() == "No key file found. Start the app with APP_ENV=local first."
