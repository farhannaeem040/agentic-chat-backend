# Workflow: feature 2a, Read a token (docs/nodes/02-gateway.md, GW-1 and the refusal part of
# GW-2). read_token() takes a signed JWT and, only when it is genuine and complete, returns the
# caller's user id, name, role and language. Nothing outside this file calls it yet; feature 2b
# wires it into the chat route.
# Returns: a TokenResult (user_id, role, user_name, language) on success; raises TokenRejected on
# every bad token.
# Sample input: a JWT signed with the project's JWT_SECRET, carrying sub="cus_8812",
# name="Sara Khan", role="customer", language="ar"
# Sample output: TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="ar")
from dataclasses import dataclass  # dataclass = the plain, typed shape TokenResult uses

import jwt  # jwt = PyJWT; decodes and verifies the signed token (research.md Decision 1)

from app.core.config import Settings  # Settings = where JWT_SECRET lives, e.g. Settings().jwt_secret


class TokenRejected(Exception):  # TokenRejected = the one error every bad token raises (FR-006)
    pass  # no extra fields; every raise site below passes the same fixed message, "token rejected"


@dataclass
class TokenResult:  # TokenResult = the caller's identity, learned only from a verified token
    user_id: str  # user_id = e.g. "cus_8812"; always the token's own "sub" claim
    role: str  # role = e.g. "customer"; always the token's own "role" claim
    user_name: str  # user_name = e.g. "Sara Khan"; always the token's own "name" claim
    language: str = "en"  # language = e.g. "ar"; the token's own "language" claim, or "en" if absent


def read_token(token: str) -> TokenResult:
    # token = e.g. a JWT string, or None, or "", or a malformed string

    # Stage 1: reject a missing or empty token before touching the decoding library at all.
    if not token:  # catches both token is None and token == "" (FR-005)
        raise TokenRejected("token rejected") from None  # from None: hides the empty/None input

    # Stage 2: decode and verify the token in one call. algorithms=["HS256"] rejects any other
    # signing method, including an unsigned "alg: none" token (FR-003). options={"require": [...]}
    # rejects a token missing exp, sub, role or name entirely. jwt.InvalidTokenError is the one base
    # class PyJWT uses for every failure here: expired, wrong signature, wrong/absent algorithm,
    # and a missing required claim (research.md Decision 5) — so one except clause covers FR-005.
    try:
        payload = jwt.decode(
            token,  # token = the same string checked in stage 1
            Settings().jwt_secret.get_secret_value(),  # secret = the project's configured JWT_SECRET, e.g. a 48-character string
            algorithms=["HS256"],  # algorithms = only HS256 is ever accepted
            options={"require": ["exp", "sub", "role", "name"]},  # require = exp, sub, role and name must all be present
        )  # payload = e.g. {"sub": "cus_8812", "role": "customer", "name": "Sara Khan", "exp": 1798019524}
    except jwt.InvalidTokenError:
        raise TokenRejected("token rejected") from None  # from None: hides the library's own error text

    # Stage 3: PyJWT only checks that "sub", "role" and "name" are present, never their type or
    # emptiness — a token with sub=8812 (a number) or role="" would otherwise pass stage 2 silently (FR-005).
    user_id = payload["sub"]  # user_id = e.g. "cus_8812", or something bad like 8812 or ""
    role = payload["role"]  # role = e.g. "customer", or something bad like "" or 7

    if not isinstance(user_id, str) or not user_id:  # user_id must be a non-empty string
        raise TokenRejected("token rejected") from None

    if not isinstance(role, str) or not role:  # role must be a non-empty string
        raise TokenRejected("token rejected") from None

    user_name = payload["name"]  # user_name = e.g. "Sara Khan", or something bad like "" or 8812

    if not isinstance(user_name, str) or not user_name:  # name must be a non-empty string (FR-003)
        raise TokenRejected("token rejected") from None

    language = payload.get("language", "en")  # language = e.g. "ar"; "en" when the claim is absent

    if language not in ("en", "ar"):  # only "en" or "ar" are accepted; anything else is refused (FR-004)
        raise TokenRejected("token rejected") from None

    return TokenResult(
        user_id=user_id, role=role, user_name=user_name, language=language
    )  # every check passed; e.g. TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="ar")
