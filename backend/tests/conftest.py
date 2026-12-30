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

import jwt  # jwt = PyJWT; build_valid_token() signs test tokens the same way a real one would be signed
import pytest  # pytest = provides the autouse fixture below

from app.core.config import Settings  # Settings = reads the fake JWT_SECRET set below, for build_valid_token()

os.environ["POSTGRES_DB"] = "test_db"  # POSTGRES_DB = fake; no real database by this name needs to exist
os.environ["POSTGRES_USER"] = "test_user"  # POSTGRES_USER = fake; never a real credential
os.environ["POSTGRES_PASSWORD"] = "test-password-not-real"  # POSTGRES_PASSWORD = fake; tests assert it never leaks
os.environ["POSTGRES_PORT"] = "59999"  # POSTGRES_PORT = 59999, a port nothing listens on, so connecting always fails fast
os.environ["APP_ENV"] = "test"  # APP_ENV = "test", one of the three values Settings accepts
os.environ["LOG_DIR"] = tempfile.mkdtemp()  # LOG_DIR = a fresh temp folder; tests never touch the real logs/ folder
os.environ["JWT_SECRET"] = "test-jwt-secret-at-least-32-characters-long"  # JWT_SECRET = a fake, 43-character secret; real tokens in test_gateway_token.py are signed with this same value, never a real one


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
    secret = Settings().jwt_secret.get_secret_value()  # secret = read fresh from Settings(), never a repeated literal
    return jwt.encode(claims, secret, algorithm="HS256")  # returns a signed JWT string, e.g. "eyJhbGciOi..."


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
