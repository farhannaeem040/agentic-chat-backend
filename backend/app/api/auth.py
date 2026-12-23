# Workflow: feature 2b, Protect the chat route (docs/nodes/02-gateway.md, GW-2 and GW-5).
# get_current_caller() is a FastAPI dependency: a route declares it with Depends(), and FastAPI
# calls it before the route's own body is parsed or validated. It reads the Authorization header,
# requires the exact form "Bearer <token>", and calls feature 2a's read_token() to verify it. Any
# problem at all — a missing header, a scheme other than Bearer, an empty token, or a token
# read_token() itself rejects — raises the one fixed 401. The caller of get_current_caller() never
# sees why a token failed, only that it did.
# Returns: a TokenResult (user_id, role) on success; raises HTTPException(401) on every refusal.
# Sample input: authorization = "Bearer <a JWT signed with the project's JWT_SECRET>"
# Sample output: TokenResult(user_id="cus_8812", role="customer")
from fastapi import Header, HTTPException  # Header = reads the Authorization header; HTTPException = the one 401 shape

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
