# Contract: GET /readyz

## Request

```text
GET /readyz
```

No path parameters, no query parameters, no request body, no authentication (same as the existing `GET /healthz`).

## Responses

### 200 — database reachable

```json
{"status": "ok"}
```

Returned when one trivial query (`select 1`) against the database succeeds within the connection's 2-second timeout.

### 503 — database unreachable

```json
{"status": "database unavailable"}
```

Returned when the database does not answer — connection refused, connection timed out (>2s), authentication failure, or any other error reaching or querying it. The response body is a fixed literal in both success and failure cases; it never includes the underlying error, a hostname, a port, or any configured credential (FR-009).

## Behavior guarantees

- Never raises an unhandled exception back to the caller: any failure to reach the database is translated into the 503 response above, not a 500.
- Never blocks for more than about 2 seconds (FR-006): the underlying connection attempt carries its own `connect_timeout`, so the route always resolves one way or the other.
- Independent of `GET /healthz`: `/healthz` MUST keep returning `200 {"status": "ok"}` regardless of what `/readyz` reports (FR-007).
- Stateless and read-only: calling it any number of times has no side effect beyond the one throwaway query.

## Out of scope

- No query parameters, headers, or request body are read.
- No table is created, read, or written; the "trivial query" is `select 1`, not a query against application data (that begins in feature 1c3).
- No other new route is added by this feature.
