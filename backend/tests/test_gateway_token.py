# Workflow: proves feature 2a's read_token() end to end, offline. Every token here is built and
# signed by this file itself, using the same fake JWT_SECRET conftest.py sets before any import
# (never a real secret). Three tests prove the valid cases; eighteen prove the rejection cases.
# Each bad token has exactly one fault and is otherwise complete, so no other check can reject it
# first and hide a broken one. Each rejection test checks that str(error) is the exact fixed message and never
# the token or the secret.
# Returns: nothing; pytest reports pass/fail.
# Sample input: a JWT built with jwt.encode({"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": ...})
# Sample output: TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="en"), or a raised TokenRejected
import datetime  # datetime = builds each token's "exp" claim, e.g. now + 5 minutes

import jwt  # jwt = PyJWT; this test file signs its own tokens the same way read_token expects
import pytest  # pytest = the test runner; pytest.raises() checks the expected rejection

from app.core.config import Settings  # Settings = reads the same fake JWT_SECRET conftest.py sets
from app.gateway.token import TokenRejected, TokenResult, read_token  # the capability under test

SECRET = Settings().jwt_secret.get_secret_value()  # SECRET = the one fake secret from conftest.py, e.g. 43 characters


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
        SECRET,  # signed with the configured secret
        algorithm="HS256",  # the one accepted algorithm
    )  # token = a well-formed, correctly signed JWT
    result = read_token(token)  # result = what read_token makes of it
    assert result == TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="en")  # exactly the right identity


def test_valid_token_with_language_returns_it() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "ar", "exp": _future_exp()},
        SECRET,
        algorithm="HS256",
    )  # token = a well-formed, correctly signed JWT carrying an explicit language
    result = read_token(token)  # result = what read_token makes of it
    assert result == TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="ar")  # exactly the right identity


def test_valid_token_without_language_defaults_to_en() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},  # no "language" key at all
        SECRET,
        algorithm="HS256",
    )
    result = read_token(token)  # result = what read_token makes of it
    assert result.language == "en"  # absent language claim defaults to "en"
    assert result.user_id == "cus_8812"  # every other field is unchanged
    assert result.role == "customer"
    assert result.user_name == "Sara Khan"


# ---------------------------------------------------------------------------
# User Story 2 (P2): every kind of bad token is refused the same safe way
# ---------------------------------------------------------------------------


def _assert_rejected_safely(bad_token, secret_text: str) -> None:
    # bad_token = whatever read_token is given, e.g. None, "", or a signed-but-wrong token
    # secret_text = the real secret value, so the assertion below can prove it never leaks
    with pytest.raises(TokenRejected) as excinfo:
        read_token(bad_token)
    message = str(excinfo.value)  # message = e.g. "token rejected"
    assert message == "token rejected"  # the one fixed message, nothing else
    assert secret_text not in message  # the configured secret never appears
    if isinstance(bad_token, str):
        assert bad_token not in message or bad_token == ""  # the original token text never appears


def test_missing_token_is_rejected() -> None:
    _assert_rejected_safely(None, SECRET)  # token = None


def test_empty_token_is_rejected() -> None:
    _assert_rejected_safely("", SECRET)  # token = ""


def test_malformed_token_is_rejected() -> None:
    _assert_rejected_safely("not-a-jwt-at-all", SECRET)  # token = plain text, not a JWT shape


def test_wrong_secret_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},
        "a-completely-different-secret-value",  # signed with a secret that is not SECRET
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_unsigned_token_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},
        key=None,  # key=None, algorithm="none" = the classic "alg: none" attack, no signature at all
        algorithm="none",
    )
    _assert_rejected_safely(token, SECRET)


def test_wrong_algorithm_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()},
        SECRET,  # the correct secret, but...
        algorithm="HS512",  # ...signed with HS512, not the one accepted algorithm, HS256
    )
    _assert_rejected_safely(token, SECRET)


def test_expired_token_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _past_exp()},  # exp = 5 minutes ago
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_no_exp_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer"},  # no "exp" claim at all
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_no_sub_is_rejected() -> None:
    token = jwt.encode(
        {"name": "Sara Khan", "role": "customer", "exp": _future_exp()},  # no "sub" claim at all
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_no_role_is_rejected() -> None:
    token = jwt.encode(
        {"name": "Sara Khan", "sub": "cus_8812", "exp": _future_exp()},  # no "role" claim at all
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_numeric_sub_is_rejected() -> None:
    token = jwt.encode(
        {"sub": 8812, "name": "Sara Khan", "role": "customer", "exp": _future_exp()},  # sub = 8812, a number, not a string
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_empty_role_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "", "exp": _future_exp()},  # role = "", present but empty
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_no_name_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "role": "customer", "exp": _future_exp()},  # no "name" claim at all
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_empty_name_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "", "role": "customer", "exp": _future_exp()},  # name = "", present but empty
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_numeric_name_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": 8812, "role": "customer", "exp": _future_exp()},  # name = 8812, a number, not a string
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_unsupported_language_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "fr", "exp": _future_exp()},  # language = "fr", not accepted
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_non_string_language_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": 7, "exp": _future_exp()},  # language = 7, a number, not a string
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)


def test_token_with_empty_language_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "", "exp": _future_exp()},  # language = "", present but empty
        SECRET,
        algorithm="HS256",
    )
    _assert_rejected_safely(token, SECRET)
