# Workflow: pytest loads this file before it imports any test module in this folder. Setting these
# variables here, at module load time (not inside a fixture function), guarantees they are already
# set by the time a test file does `from app.main import app` — an autouse fixture would run too
# late, after that import has already failed (Settings() would raise for a missing required field).
# Returns: nothing; this file's only job is the side effect of setting these environment variables.
# Sample input: none (runs automatically for every test in this folder and its subfolders).
# Sample output: os.environ["APP_ENV"] == "test" and os.environ["POSTGRES_PORT"] == "59999" for the
#                whole test session.
import datetime  # datetime = builds a token's "exp" claim for build_valid_token() below
import os  # os = used to set env vars before any test module imports app.main
import tempfile  # tempfile = creates a fresh temporary folder for LOG_DIR, e.g. "C:\\...\\Temp\\tmpabcdefg"
from pathlib import Path  # Path = the type of pytest's own tmp_path folder

import jwt  # jwt = PyJWT; build_valid_token() signs test tokens the same way a real one would be signed
import pytest  # pytest = provides the autouse fixture below
from cryptography.hazmat.primitives import serialization  # serialization = turns a key into PEM text

os.environ["POSTGRES_DB"] = "test_db"  # POSTGRES_DB = fake; no real database by this name needs to exist
os.environ["POSTGRES_USER"] = "test_user"  # POSTGRES_USER = fake; never a real credential
os.environ["POSTGRES_PASSWORD"] = "test-password-not-real"  # POSTGRES_PASSWORD = fake; tests assert it never leaks
os.environ["POSTGRES_PORT"] = "59999"  # POSTGRES_PORT = 59999, a port nothing listens on, so connecting always fails fast
os.environ["APP_ENV"] = "test"  # APP_ENV = "test", one of the three values Settings accepts
os.environ["LOG_DIR"] = tempfile.mkdtemp()  # LOG_DIR = a fresh temp folder; tests never touch the real logs/ folder

import app.main  # runs the real startup, so the "test" key pair exists before any test file builds a token
from app.db import cxi  # cxi = the CXI connections; the fixture at the end keeps tests away from real ones
from app.gateway.keys import current_keys  # current_keys = that key pair, for build_valid_token() below


def build_valid_token(
    sub: str = "cus_8812",
    role: str = "customer",
    expired: bool = False,
    name: str = "Sara Khan",
    language: str | None = None,
) -> str:
    # sub = e.g. "cus_8812"; role = e.g. "customer"; expired = True to build an already-expired token
    # name = e.g. "Sara Khan", always included; language = e.g. "ar", or None to omit the claim entirely
    now = datetime.datetime.now(datetime.timezone.utc)  # now = the current, timezone-aware moment
    if expired:
        exp = now - datetime.timedelta(minutes=5)  # exp = 5 minutes in the past -> an expired token
    else:
        exp = now + datetime.timedelta(minutes=5)  # exp = 5 minutes from now -> a token that is still valid
    claims = {"sub": sub, "role": role, "name": name, "exp": exp}  # claims = e.g. {"sub": "cus_8812", "role": "customer", "name": "Sara Khan", "exp": <future>}
    if language is not None:  # only add "language" when the caller asked for a specific value
        claims["language"] = language  # claims["language"] = e.g. "ar"
    private_key = current_keys().private_key  # private_key = the throwaway key made at startup, never stored in the repo
    return jwt.encode(claims, private_key, algorithm="RS256")  # returns a signed JWT string, e.g. "eyJhbGciOi..."


def private_key_text() -> str:
    # returns one line from the middle of the test private key, e.g. 64 random looking characters, so a
    # test can prove the key never leaks, not even with its line breaks changed
    key_bytes = current_keys().private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
    lines = key_bytes.decode().splitlines()  # lines = e.g. ["-----BEGIN PRIVATE KEY-----", "MIIE...", ...]
    return lines[len(lines) // 2]


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    # autouse=True = runs before every single test in this folder, with no test needing to ask for it
    from app.gateway.rate_limit import limiter  # limiter = feature 2c's one shared instance, imported here

    # The shared limiter lives for the whole pytest session (built once, at import time) — exactly
    # as production requires. Several existing tests already send chat requests as cus_8812; across
    # a whole test session, their combined count would eventually exceed RATE_LIMIT_PER_MINUTE and
    # fail with 429 for a reason that has nothing to do with what any one test actually checks.
    limiter._requests.clear()  # clears every caller's recorded requests, e.g. {} before this test runs
    yield  # the test itself runs here; nothing needs to happen afterward


@pytest.fixture(autouse=True)
def no_real_cxi_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # autouse=True = runs before every test, so no test can read a real CXI login from backend/.env or
    # from this computer's environment (feature 4c, FR-015). A test sets the values it needs itself.
    monkeypatch.setattr(cxi, "ENV_FILE", str(tmp_path / "no-such-file.env"))  # this file does not exist
    for name in list(os.environ):  # name = e.g. "PATH" or "ADMIN_DB_URL"; list() = a copy, because names are removed
        if name.endswith("_DB_URL"):
            monkeypatch.delenv(name)  # put back by pytest after the test
