# Quickstart: Protect the chat route

How to prove this feature works, end to end, after it is implemented. Everything here runs
offline — no database, no Docker, no model provider.

## Prerequisites

- Feature 2a is in place: `backend/.env` already has `JWT_SECRET`, and `backend/tests/conftest.py`
  already sets a fake one for tests.
- No new package to install for this feature (plan.md Primary Dependencies).

## 1. Run the new dependency's own tests

```powershell
cd backend
uv run pytest tests/test_api_auth.py -v
```

**Expected**: every case from spec FR-002 (missing header, wrong scheme, empty token, and every
`read_token`-rejected shape feature 2a already covers) raises the one `HTTPException(401,
"Unauthorized", headers={"WWW-Authenticate": "Bearer"})`; a valid token returns the right
`TokenResult`. All pass, no network or database access.

## 2. Run the full chat-route suite

```powershell
uv run pytest tests/test_chat_route.py -v
```

**Expected**: every test feature 1d3 wrote still passes, now sending a valid token via the shared
`build_valid_token()` helper; new tests prove the 401 ordering (an empty body with no token gets
401, never 422 — contracts/chat-endpoint.md's last row), the extra-field-still-422 case with a
valid token (spec User Story 3), and that the `user_id` reaching `run_chat` is the token's own
`sub` (research.md Decision 6's monkeypatch technique) — never a placeholder, never the body.

## 3. Confirm the layer rule holds

```powershell
uv run pytest tests/test_layer_rules.py -v
```

**Expected**: passes — `backend/app/api/auth.py` imports `app.gateway.token`, now permitted by
`ALLOWED_TARGETS["api"]` including `"gateway"`; nothing else changed.

## 4. Confirm health and readiness stay open

```powershell
uv run pytest tests/test_health.py tests/test_ready.py -v
```

**Expected**: passes unchanged — no token is required or read by either route (spec FR-008).

## 5. Run the whole suite

```powershell
uv run pytest
```

**Expected**: every test in the project passes, including every test from every earlier feature.

## 6. Manual sanity check (optional)

From `backend/`, with the server running (`uv run uvicorn app.main:app --reload`) and a token
built the same way `conftest.py`'s `build_valid_token()` does (signed with the real `JWT_SECRET`
from `.env`, not the test fake):

```powershell
# No token at all -> 401, not 422, even with an empty body
curl -i -X POST http://localhost:8000/api/v1/chat -H "Content-Type: application/json" -d "{}"

# A valid token and the project's own example message -> 200
curl -i -X POST http://localhost:8000/api/v1/chat `
  -H "Authorization: Bearer <a real token>" `
  -H "Content-Type: application/json" `
  -d '{"message": "I was charged twice for invoice INV-1043, please refund the extra payment."}'
```

The first call's body is `{"detail": "Unauthorized"}`, with a `WWW-Authenticate: Bearer` header
and no mention of the missing message. The second succeeds with `{"reply": "Not built yet"}`,
mirroring the project's own running example (`cus_8812`, role `customer`) used everywhere else in
`docs/examples/refund_dispute.md`.
