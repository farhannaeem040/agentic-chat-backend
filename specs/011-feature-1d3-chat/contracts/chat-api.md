# API Contract: POST /api/v1/chat

## Request

```
POST /api/v1/chat
Content-Type: application/json
```

Body (see data-model.md for full field rules):

```json
{
  "message": "I was charged twice for invoice INV-1043, please refund the extra payment."
}
```

- `message` is required, 1–4000 characters.
- No field besides `message` is accepted; any other key (for example `user_id`) makes the whole
  request invalid.

## Responses

### 200 OK — valid request

```json
{
  "reply": "Not built yet"
}
```

Headers include `X-Request-ID` (the project's existing, already-present request-tracking header —
added by the middleware in `app/main.py`; this route adds nothing itself to produce it).

### 422 Unprocessable Entity — invalid request

Returned, using FastAPI's own default validation-error body, when any of:

- `message` is missing from the body
- `message` is an empty string
- `message` is longer than 4000 characters
- the body contains any field other than `message`

No reply is generated in any of these cases (the service function, `run_chat()`, is never called).

## What this route does not do

Per spec.md's scope (FR-012) and plan.md: no login, no database read or write, no model call, no
tool call, no streaming, and no route besides this one.
