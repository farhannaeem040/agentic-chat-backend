# Quickstart: Sign tokens with RS256

Run everything from `backend/`. No database or Docker is needed, except for step 6.

1. **Tests**: `uv sync`, then `uv run pytest`. All pass.
2. **Start locally**: with `APP_ENV=local` in `.env`, run `uv run uvicorn app.main:app`. It starts, and
   `.local/jwt_private_key.pem` exists. `git status` does not list it.
3. **Use a token**, in a second terminal:

   ```powershell
   $token = uv run python scripts/make_token.py
   $body = '{"message": "I was charged twice for invoice INV-1043, please refund the extra payment."}'
   Invoke-RestMethod http://127.0.0.1:8000/api/v1/chat -Method Post -ContentType application/json -Headers @{Authorization = "Bearer $token"} -Body $body
   ```

   Expected: `Not built yet`.
4. **Refusals**: make a token with `--language fr` and send it: 401. Restart the app and send the token
   from step 3 again: 401. A new token works.
5. **Production**: stop the app, then run it with a missing key:

   ```powershell
   $env:APP_ENV = "prod"; $env:JWT_PUBLIC_KEY = ""
   uv run uvicorn app.main:app
   Remove-Item Env:APP_ENV, Env:JWT_PUBLIC_KEY
   ```

   Expected: it stops with the `JWT_PUBLIC_KEY` error in [the contract](./contracts/token-signing.md).
6. **Docker image** (needs Docker): `docker compose build app`, then
   `docker compose run --rm --no-deps app ls -a /app`. The list has no `.local`.
7. **Nothing left behind**: search `app`, `tests`, `.env.example` and the README for `JWT_SECRET`. No
   result. `.env` and `.env.example` list the same setting names.
