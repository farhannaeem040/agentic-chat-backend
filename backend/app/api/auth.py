# Workflow: feature 2b, Protect the chat route (docs/nodes/02-gateway.md, GW-2 and GW-5), plus
# feature 2c, Rate limit (GW-3). get_current_caller() is a FastAPI dependency: a route declares it
# with Depends(), and FastAPI calls it before the route's own body is parsed or validated. It reads
# the Authorization header, requires the exact form "Bearer <token>", and calls feature 2a's
# read_token() to verify it. Any problem at all — a missing header, a scheme other than Bearer, an
# empty token, or a token read_token() itself rejects — raises the one fixed 401. The caller of
# get_current_caller() never sees why a token failed, only that it did.
# enforce_rate_limit() depends on get_current_caller(), so it only ever runs for an
# already-verified caller, and a 401 always wins over a 429. It calls feature 2c's shared
# limiter.check() with that caller's own user id; a refusal raises the one fixed 429.
# Returns: get_current_caller() returns a TokenResult (user_id, role, user_name, language) on
#          success, or raises HTTPException(401). enforce_rate_limit() returns that same
#          TokenResult unchanged on success, or raises HTTPException(429).
# Sample input: authorization = "Bearer <a JWT signed with the login service's private key>"
# Sample output: TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="ar")
from fastapi import Depends, Header, HTTPException  # Depends = wires enforce_rate_limit onto get_current_caller

from app.gateway.rate_limit import limiter  # limiter = feature 2c's one shared RateLimiter instance
from app.gateway.token import TokenRejected, TokenResult, read_token  # feature 2a's own verification, unchanged


def _unauthorized() -> HTTPException:
    # one small helper so the fixed 401 shape is written once, not at every raise site below
    return HTTPException(
        status_code=401,  # status_code = 401, the one status every refusal in this file uses
        detail="Unauthorized",  # detail = the one fixed body, e.g. {"detail": "Unauthorized"}; never the real reason
        headers={"WWW-Authenticate": "Bearer"},  # headers = tells the caller which scheme is expected
    )


def get_current_caller(authorization: str | None = Header(default=None)) -> TokenResult:
    # authorization = e.g. "Bearer eyJhbGciOi...", or None if the header was never sent

    if authorization is None:  # a request with no Authorization header at all
        raise _unauthorized() from None

    parts = authorization.split(" ", 1)  # parts = e.g. ["Bearer", "eyJhbGciOi..."], or ["Bearer"] with no space
    if len(parts) != 2:  # no space at all, so there is no token after the scheme
        raise _unauthorized() from None

    scheme, token = parts  # scheme = e.g. "Bearer"; token = e.g. "eyJhbGciOi..." or "" or "   "
    if scheme != "Bearer":  # exact, case-sensitive match; any other scheme (e.g. "Basic") is refused
        raise _unauthorized() from None

    if not token.strip():  # token is empty, or only whitespace, after the "Bearer " prefix
        raise _unauthorized() from None

    try:
        return read_token(token)  # read_token = feature 2a's own verification; returns TokenResult on success
    except TokenRejected:
        raise _unauthorized() from None  # hides read_token's own exception chain from the response too


def enforce_rate_limit(caller: TokenResult = Depends(get_current_caller)) -> TokenResult:
    # caller = the already-verified TokenResult from get_current_caller, e.g. user_id="cus_8812"
    wait_seconds = limiter.check(caller.user_id)  # wait_seconds = None (allowed) or e.g. 42 (refused)
    # This call is also what records an allowed request — so a request that passes here but later
    # fails body validation (422) still counts toward caller.user_id's own limit (spec FR-008),
    # with no extra code needed.
    if wait_seconds is not None:
        raise HTTPException(
            status_code=429,  # status_code = 429, the one status every rate-limit refusal uses
            detail="Too many requests",  # detail = the one fixed body; never the token, secret or user id
            headers={"Retry-After": str(wait_seconds)},  # headers = e.g. {"Retry-After": "42"}
        ) from None
    return caller  # allowed; passed through unchanged, e.g. TokenResult(user_id="cus_8812", role="customer")
