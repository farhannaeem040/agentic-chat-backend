# Contract addendum: `POST /api/v1/chat` gains a 429 case

What this feature adds on top of `014-protect-chat-route/contracts/chat-endpoint.md`'s own
request/response table. Everything there (the `Authorization` header requirement, the body shape,
the 401 and 422 cases, `/healthz`/`/readyz` being untouched) is unchanged; only the rows below are
new, and the ordering column states where the new check sits relative to the existing ones.

## New response row

| Condition | Status | Body | Headers |
|---|---|---|---|
| Valid token, but this caller has already made `RATE_LIMIT_PER_MINUTE` (default 20) requests in the trailing 60 seconds | `429` | `{"detail": "Too many requests"}` | `Retry-After: <n>` (whole seconds, rounded up, at least 1), `X-Request-ID` |

## Ordering (supersedes the previous contract's rows where they overlap)

| Caller's situation | Result |
|---|---|
| No valid token at all | `401` (unchanged from `014-protect-chat-route`) — never reaches the rate check |
| Valid token, limit already reached | `429` — never reaches body validation, regardless of whether the body would itself have been valid |
| Valid token, limit not reached, invalid body (empty, missing `message`, over-length, extra field) | `422` (unchanged from `014-protect-chat-route`/`011-feature-1d3-chat`) — **and** this request still counts toward the caller's limit |
| Valid token, limit not reached, valid body | `200` (unchanged) |

## What counts toward the limit, and what does not

| Case | Counts? |
|---|---|
| Refused with `401` (no verified identity yet) | No — there is no caller to count it against |
| Refused with `429` (the request that triggers the refusal itself) | No — a refusal is never itself recorded |
| Passes the token and rate checks, then refused with `422` | **Yes** |
| Succeeds with `200` | Yes |

## What the 429 body and headers never contain

- The caller's token.
- The project's configured `JWT_SECRET` value.
- The caller's own user id.

## `GET /healthz`, `GET /readyz`

Unchanged from every earlier feature. Neither route gained the rate-limit dependency; neither is
ever refused for any caller's own request pace.
