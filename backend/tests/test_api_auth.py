# Workflow: proves feature 2b's get_current_caller() dependency on its own, offline, with no HTTP
# request involved — it is called directly, the same way FastAPI's Depends() would call it. Every
# token here is built with the shared build_valid_token() helper from conftest.py, signed with the
# throwaway private key the app made at startup.
# Returns: nothing; pytest reports pass/fail.
# Sample input: get_current_caller(authorization="Bearer <a signed JWT>")
# Sample output: TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="en"), or a raised HTTPException(401)
import datetime  # datetime = builds the wrong-key token's own exp claim below
import jwt  # jwt = PyJWT; builds the one wrong-key token this file signs by hand
import pytest  # pytest = provides pytest.raises() for every rejection test below
from cryptography.hazmat.primitives.asymmetric import rsa  # rsa = makes the wrong key for one test below
from fastapi import HTTPException  # HTTPException = the one error type every rejection below must raise

from app.api.auth import get_current_caller  # get_current_caller = the one dependency under test
from app.gateway.keys import current_keys  # current_keys = the throwaway key pair the app made at startup
from app.gateway.token import TokenResult  # TokenResult = the shape get_current_caller returns on success
from tests.conftest import build_valid_token  # build_valid_token = signs a test token with the test private key


def _assert_unauthorized(authorization) -> None:
    # authorization = e.g. None, "Basic ...", "Bearer", or a bad token string
    with pytest.raises(HTTPException) as excinfo:
        get_current_caller(authorization=authorization)
    error = excinfo.value  # error = the raised HTTPException
    assert error.status_code == 401  # the one status every refusal uses
    assert error.detail == "Unauthorized"  # the one fixed body, never the real reason
    assert error.headers == {"WWW-Authenticate": "Bearer"}  # the one fixed header


def test_valid_token_returns_token_result() -> None:
    token = build_valid_token(sub="cus_8812", role="customer", name="Sara Khan")  # token = a well-formed, correctly signed JWT
    result = get_current_caller(authorization=f"Bearer {token}")  # result = what the dependency makes of it
    assert result == TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="en")  # exactly the right identity


def test_missing_header_is_rejected() -> None:
    _assert_unauthorized(None)  # no Authorization header at all


def test_non_bearer_scheme_is_rejected() -> None:
    _assert_unauthorized("Basic dXNlcjpwYXNz")  # a different, valid-looking scheme, still refused


def test_empty_bearer_token_is_rejected() -> None:
    for authorization in ["Bearer", "Bearer ", "Bearer   "]:  # no space, one space, spaces only
        _assert_unauthorized(authorization)


def test_expired_token_is_rejected() -> None:
    token = build_valid_token(expired=True)  # token = correctly signed, but its exp is 5 minutes in the past
    _assert_unauthorized(f"Bearer {token}")


def test_wrong_signature_token_is_rejected() -> None:
    exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)  # exp = 5 minutes from now
    claims = {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": exp}  # claims = a valid-looking shape
    other_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)  # a key the app does not know
    token = jwt.encode(claims, other_private_key, algorithm="RS256")  # signed with the wrong private key
    _assert_unauthorized(f"Bearer {token}")


def test_malformed_token_is_rejected() -> None:
    _assert_unauthorized("Bearer not-a-jwt-at-all")  # plain text, not a JWT shape at all


def test_token_with_no_name_is_rejected() -> None:
    exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)  # exp = 5 minutes from now
    claims = {"sub": "cus_8812", "role": "customer", "exp": exp}  # claims = no "name" claim at all
    token = jwt.encode(claims, current_keys().private_key, algorithm="RS256")  # signed with the right key
    _assert_unauthorized(f"Bearer {token}")


def test_token_with_unsupported_language_is_rejected() -> None:
    exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)  # exp = 5 minutes from now
    claims = {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "fr", "exp": exp}  # language = "fr", not accepted
    token = jwt.encode(claims, current_keys().private_key, algorithm="RS256")  # signed with the right key
    _assert_unauthorized(f"Bearer {token}")
