# Contract: `POST /api/v1/chat`

What changes, and what stays the same, for this one existing route. Everything not listed here is
unchanged from feature 1d3.

## Request

| Part | Requirement | New in this feature? |
|---|---|---|
| `Authorization` header | Required. Must read exactly `Bearer <token>` (case-sensitive scheme, one space, a non-empty token). | **Yes** |
| Body | Unchanged: `{"message": "<1-4000 chars>"}`, `extra="forbid"` — any other field (including an attempted `user_id`) is rejected. | No (feature 1d3) |

## Responses

| Condition | Status | Body | Headers |
|---|---|---|---|
| Valid token **and** valid body | `200` | `{"reply": "Not built yet"}` (unchanged placeholder) | `X-Request-ID` (unchanged) |
| Missing `Authorization` header | `401` | `{"detail": "Unauthorized"}` | `WWW-Authenticate: Bearer`, `X-Request-ID` |
| Header scheme is not `Bearer` | `401` | `{"detail": "Unauthorized"}` | `WWW-Authenticate: Bearer`, `X-Request-ID` |
| Token is empty (`Bearer` with nothing after it) | `401` | `{"detail": "Unauthorized"}` | `WWW-Authenticate: Bearer`, `X-Request-ID` |
| Token fails verification (expired, wrong signature, malformed, missing claims — any case feature 2a's `read_token` rejects) | `401` | `{"detail": "Unauthorized"}` | `WWW-Authenticate: Bearer`, `X-Request-ID` |
| Valid token, but body is empty, missing `message`, over-length, or has an extra field | `422` | FastAPI's own validation-error shape (unchanged from feature 1d3) | `X-Request-ID` |
| **No** valid token **and** an invalid/empty body | `401` (not `422`) | `{"detail": "Unauthorized"}` | `WWW-Authenticate: Bearer`, `X-Request-ID` |

The last row is the one new ordering guarantee this feature adds (spec FR-003): a missing/invalid
token always wins over a body problem, never the reverse.

## What the 401 body and headers never contain

- The original token text.
- The project's configured `JWT_SECRET` value.
- Which specific check failed (missing header vs. wrong scheme vs. expired vs. wrong signature,
  etc. — all produce the identical response above).

## `GET /healthz`, `GET /readyz`

Unchanged. No `Authorization` header is required or read by either route.
