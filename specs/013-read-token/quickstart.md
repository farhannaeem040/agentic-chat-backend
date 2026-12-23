# Quickstart: Read a token

How to prove this feature works, end to end, after it is implemented. Everything here runs
offline — no database, no Docker, no model provider.

## Prerequisites

- `backend/.env` already has the seven existing keys (`APP_ENV`, `LOG_DIR`, `POSTGRES_*`); this
  feature adds one more, `JWT_SECRET`, with your own value (see data-model.md — never commit or
  print the real value).
- `PyJWT` is installed: `cd backend` then `uv sync` (picks up the `uv add pyjwt` already run).

## 1. Run the new test file alone

```powershell
cd backend
uv run pytest tests/test_gateway_token.py -v
```

**Expected**: every case from spec FR-005 (missing, empty, expired, no `exp`, wrong secret, wrong
algorithm/unsigned, malformed, no `sub`, no `role`, non-string/empty `sub` or `role`) raises
`TokenRejected`, and the one valid-token case (`sub="cus_8812"`, `role="customer"`) returns a
`TokenResult` with those exact values. All pass, with no network or database access.

## 2. Confirm the error never leaks the token or the secret

Still inside `test_gateway_token.py`, each rejection case asserts `str(error) == "token rejected"`
(or at minimum that neither the original token text nor the test's fake secret appears in
`str(error)`). A passing run is itself the proof for spec SC-003 — no manual inspection needed.

## 3. Confirm the settings rule still holds

```powershell
uv run pytest tests/test_settings_sync.py -v
```

**Expected**: passes unchanged (research.md Decision 6) — proves `JWT_SECRET` was added to both
`Settings` and `backend/.env.example` together, with no key drift between them.

## 4. Confirm the new layer follows the project's import rules

```powershell
uv run pytest tests/test_layer_rules.py -v
```

**Expected**: passes — `backend/app/gateway/token.py` only imports `app.core.config` (and
`PyJWT`/`dataclasses`, both outside `app`), which the updated `ALLOWED_TARGETS` table now permits.

## 5. Run the whole suite

```powershell
uv run pytest
```

**Expected**: every test in the project passes, including every test from every earlier feature —
this feature changes no existing behavior outside what is listed in plan.md's Project Structure.

## 6. Manual sanity check (optional)

From `backend/`, in a `uv run python` shell, with `JWT_SECRET` set in the environment:

```python
import jwt, datetime
from app.core.config import Settings

secret = Settings().jwt_secret.get_secret_value()
now = datetime.datetime.now(datetime.timezone.utc)
token = jwt.encode(
    {"sub": "cus_8812", "role": "customer", "exp": now + datetime.timedelta(minutes=5)},
    secret,
    algorithm="HS256",
)

from app.gateway.token import read_token
print(read_token(token))  # TokenResult(user_id='cus_8812', role='customer')
print(read_token("not-a-token"))  # raises TokenRejected: token rejected
```

This mirrors the project's own running example (`cus_8812`, role `customer`) used everywhere else
in `docs/examples/refund_dispute.md`.
