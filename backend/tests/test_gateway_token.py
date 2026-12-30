# Workflow: proves feature 2a's read_token() end to end, offline. Every token here is built and
# signed by this file itself, with the throwaway private key the app made at startup
# (never a real key). Three tests prove the valid cases; twenty prove the rejection cases.
# Each bad token has exactly one fault and is otherwise complete, so no other check can reject it
# first and hide a broken one. Each rejection test checks that str(error) is the exact fixed message and never
# the token or the key.
# Returns: nothing; pytest reports pass/fail.
# Sample input: a JWT built with jwt.encode({"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": ...})
# Sample output: TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="en"), or a raised TokenRejected
import datetime  # datetime = builds each token's "exp" claim, e.g. now + 5 minutes
import base64  # base64 = encodes the parts of the one token built by hand below
import hashlib  # hashlib = sha256, for that token's signature
import hmac  # hmac = makes that token's shared secret signature
import json  # json = turns that token's header and claims into text

import jwt  # jwt = PyJWT; this test file signs its own tokens the same way read_token expects
import pytest  # pytest = the test runner; pytest.raises() checks the expected rejection
from cryptography.hazmat.primitives import serialization  # serialization = turns the public key into PEM text
from cryptography.hazmat.primitives.asymmetric import rsa  # rsa = makes the second, wrong key

from app.gateway.keys import current_keys  # current_keys = the throwaway key pair the app made at startup
from app.gateway.token import TokenRejected, TokenResult, read_token  # the capability under test
from tests.conftest import private_key_text  # private_key_text = the private key as text, to prove it never leaks

PRIVATE_KEY = current_keys().private_key  # PRIVATE_KEY = signs every token the app should accept
OTHER_PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)  # a key the app does not know


def _future_exp() -> datetime.datetime:
    # returns a timezone-aware expiry 5 minutes from now, e.g. 2026-12-23T10:05:00+00:00
    return datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)


def _past_exp() -> datetime.datetime:
    # returns a timezone-aware expiry 5 minutes in the past, e.g. 2026-12-23T09:55:00+00:00
    return datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=5)


# ---------------------------------------------------------------------------
# User Story 1 (P1): a genuine token is recognized
# ---------------------------------------------------------------------------


def test_valid_token_returns_user_id_and_role() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},  # the project's own example customer
        PRIVATE_KEY,  # signed with the matching private key
        algorithm="RS256",  # the one accepted algorithm
    )  # token = a well-formed, correctly signed JWT
    result = read_token(token)  # result = what read_token makes of it
    assert result == TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="en")  # exactly the right identity


def test_valid_token_with_language_returns_it() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "ar", "exp": _future_exp()},
        PRIVATE_KEY,
        algorithm="RS256",
    )  # token = a well-formed, correctly signed JWT carrying an explicit language
    result = read_token(token)  # result = what read_token makes of it
    assert result == TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="ar")  # exactly the right identity


def test_valid_token_without_language_defaults_to_en() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},  # no "language" key at all
        PRIVATE_KEY,
        algorithm="RS256",
    )
    result = read_token(token)  # result = what read_token makes of it
    assert result.language == "en"  # absent language claim defaults to "en"
    assert result.user_id == "cus_8812"  # every other field is unchanged
    assert result.role == "customer"
    assert result.user_name == "Sara Khan"


# ---------------------------------------------------------------------------
# User Story 2 (P2): every kind of bad token is refused the same safe way
# ---------------------------------------------------------------------------


def _assert_rejected_safely(bad_token) -> None:
    # bad_token = whatever read_token is given, e.g. None, "", or a signed-but-wrong token
    with pytest.raises(TokenRejected) as excinfo:
        read_token(bad_token)
    message = str(excinfo.value)  # message = e.g. "token rejected"
    assert message == "token rejected"  # the one fixed message, nothing else
    assert private_key_text() not in message  # the private key never appears
    if isinstance(bad_token, str):
        assert bad_token not in message or bad_token == ""  # the original token text never appears


def test_missing_token_is_rejected() -> None:
    _assert_rejected_safely(None)  # token = None


def test_empty_token_is_rejected() -> None:
    _assert_rejected_safely("")  # token = ""


def test_malformed_token_is_rejected() -> None:
    _assert_rejected_safely("not-a-jwt-at-all")  # token = plain text, not a JWT shape


def test_different_private_key_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},
        OTHER_PRIVATE_KEY,  # signed with a private key that does not match the app's public key
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_unsigned_token_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},
        key=None,  # key=None, algorithm="none" = the classic "alg: none" attack, no signature at all
        algorithm="none",
    )
    _assert_rejected_safely(token)


def test_wrong_algorithm_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},
        PRIVATE_KEY,  # the right private key, but...
        algorithm="RS512",  # ...signed with RS512, not the one accepted algorithm, RS256
    )
    _assert_rejected_safely(token)


def test_expired_token_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _past_exp()},  # exp = 5 minutes ago
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_no_exp_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer"},  # no "exp" claim at all
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_no_sub_is_rejected() -> None:
    token = jwt.encode(
        {"name": "Sara Khan", "role": "customer", "exp": _future_exp()},  # no "sub" claim at all
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_no_role_is_rejected() -> None:
    token = jwt.encode(
        {"name": "Sara Khan", "sub": "cus_8812", "exp": _future_exp()},  # no "role" claim at all
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_numeric_sub_is_rejected() -> None:
    token = jwt.encode(
        {"sub": 8812, "name": "Sara Khan", "role": "customer", "exp": _future_exp()},  # sub = 8812, a number, not a string
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_empty_role_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "", "exp": _future_exp()},  # role = "", present but empty
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_no_name_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "role": "customer", "exp": _future_exp()},  # no "name" claim at all
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_empty_name_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "", "role": "customer", "exp": _future_exp()},  # name = "", present but empty
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_numeric_name_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": 8812, "role": "customer", "exp": _future_exp()},  # name = 8812, a number, not a string
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_unsupported_language_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "fr", "exp": _future_exp()},  # language = "fr", not accepted
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_non_string_language_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": 7, "exp": _future_exp()},  # language = 7, a number, not a string
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_token_with_empty_language_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "", "exp": _future_exp()},  # language = "", present but empty
        PRIVATE_KEY,
        algorithm="RS256",
    )
    _assert_rejected_safely(token)


def test_hs256_token_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},  # complete claims
        "a-shared-secret-of-at-least-32-characters",  # signed the old way, with a shared secret
        algorithm="HS256",
    )
    _assert_rejected_safely(token)


def _base64_part(data: bytes) -> bytes:
    # data = e.g. b'{"alg": "HS256"}'; returns it the way a JWT stores each part, without "=" at the end
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def test_public_key_used_as_shared_secret_is_rejected() -> None:
    # A known attack: the public key is not secret, so an attacker signs an HS256 token with its text.
    # PyJWT refuses to make such a token, so this one is built by hand.
    public_key_text = current_keys().public_key.public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )  # public_key_text = e.g. b"-----BEGIN PUBLIC KEY-----..."
    header = {"alg": "HS256", "typ": "JWT"}  # header = claims the token uses a shared secret
    exp = int(_future_exp().timestamp())  # exp = a plain number, as a JWT stores it
    claims = {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": exp}  # complete claims
    signed_part = _base64_part(json.dumps(header).encode()) + b"." + _base64_part(json.dumps(claims).encode())
    signature = hmac.new(public_key_text, signed_part, hashlib.sha256).digest()  # the forged signature
    token = (signed_part + b"." + _base64_part(signature)).decode()  # token = a complete, forged JWT
    _assert_rejected_safely(token)
