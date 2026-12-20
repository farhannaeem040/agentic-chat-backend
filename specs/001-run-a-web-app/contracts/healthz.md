# Contract: GET /healthz

## Request

- **Method**: GET
- **Path**: `/healthz`
- **Query/body**: none
- **Headers**: none required

## Response

- **Status**: `200 OK`
- **Body** (`application/json`):

  ```json
  {"status": "ok"}
  ```

- Always exactly this body. No other fields, no variation based on input, since there is no
  input.

## Errors

- No error responses are defined for this route in this slice. Any path other than `/healthz`
  gets FastAPI's normal `404 Not Found`; that is default framework behavior, not a custom
  contract this feature implements (see spec's Edge Cases).

## Covered by

- `backend/tests/test_health.py` — calls `GET /healthz` and asserts both the status code and the
  exact body above.
