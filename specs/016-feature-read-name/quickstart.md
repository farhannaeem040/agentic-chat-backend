# Quickstart: Read name, role and language

How to prove this feature works end to end, offline. See [data-model.md](./data-model.md) for the
exact fields and defaults, and [contracts/token-claims.md](./contracts/token-claims.md) for the
full accepted-claims table.

## Prerequisites

- From `backend/`: `uv sync` (once, if not already done).
- No database, no model provider, no Docker — everything below runs fully offline.

## Run the automated checks

```powershell
cd backend
uv run pytest
```

Expected: the whole suite passes, including every new test this feature adds (see `tasks.md` once
generated) and every test that existed before it — in particular `test_layer_rules.py`, which
still passes unchanged since this feature adds no new layer and no new import edge.

To see only this feature's own gateway-level tests:

```powershell
uv run pytest tests/test_gateway_token.py -v
```

## Manually verify the one new capability

This mirrors `013-read-token`'s own quickstart, extended with the new claims. Run a short Python
snippet, in-process, no server needed — the same way `read_token()`'s own unit tests do:

```python
import datetime
import jwt
from app.core.config import Settings
from app.gateway.token import read_token

secret = Settings().jwt_secret.get_secret_value()
exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)

# A genuine token, now also carrying a name and an Arabic language preference.
token = jwt.encode(
    {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "ar", "exp": exp},
    secret,
    algorithm="HS256",
)
result = read_token(token)
assert result.user_id == "cus_8812"
assert result.user_name == "Sara Khan"
assert result.role == "customer"
assert result.language == "ar"

# The same token, minus the language claim, defaults to "en".
token_no_language = jwt.encode(
    {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": exp},
    secret,
    algorithm="HS256",
)
assert read_token(token_no_language).language == "en"
```

(`JWT_SECRET` must already be set in the environment or `backend/.env` — the same requirement
feature 2a's own quickstart already has.)

## Manually verify the full turn, through the real route

With the app running (`uv run uvicorn app.main:app` from `backend/`, `JWT_SECRET` set), sign a
token exactly as above and send it:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/chat `
  -H "Authorization: Bearer <the token from above>" `
  -H "Content-Type: application/json" `
  -d "{\"message\": \"I was charged twice for invoice INV-1043, please refund the extra payment.\"}"
```

Expected: `200 {"reply": "Not built yet"}` — unchanged from before this feature, since no graph
node reads the new fields yet (FR-008). What changed is invisible from the HTTP response: the
`AgentState` built inside `run_chat()` for this request now also carries `user_name="Sara Khan"`,
`role="customer"` and `language="ar"`, which a later feature can read without touching the token
again.

## Confirm a bad name or language is refused the same way as any other bad token

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/chat `
  -H "Authorization: Bearer <a token signed without a name claim>" `
  -H "Content-Type: application/json" `
  -d "{\"message\": \"hi\"}"
```

Expected: `401 {"detail": "Unauthorized"}` with header `WWW-Authenticate: Bearer` — identical to
the response for a missing, expired, or wrongly signed token (see
[contracts/token-claims.md](./contracts/token-claims.md)).
