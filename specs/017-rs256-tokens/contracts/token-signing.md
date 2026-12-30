# Contract: Token signing

Replaces the signing part of `specs/013-read-token` and `specs/016-feature-read-name`. The claims table
in `specs/016-feature-read-name/contracts/token-claims.md` still applies.

## Token

* Signed with **RS256** and sent as `Authorization: Bearer <token>`.
* Any other signing method, or another key, gets `401 {"detail": "Unauthorized"}` with
  `WWW-Authenticate: Bearer`, the same as every other bad token.

## Setting for the login service's public key

```
JWT_PUBLIC_KEY="-----BEGIN PUBLIC KEY-----\nMIIB...\n-----END PUBLIC KEY-----"
```

In `prod`, a missing or unusable value stops the app with:

```
JWT_PUBLIC_KEY must be an RSA public key in PEM format, at least 2048 bits
```

## Script (run from `backend/`)

```
uv run python scripts/make_token.py [--user-id ID] [--name NAME] [--role ROLE] [--language LANGUAGE]
```

| Option | Default |
|---|---|
| `--user-id` | `cus_8812` |
| `--name` | `Sara Khan` |
| `--role` | `customer` |
| `--language` | left out of the token, so the app uses `en` |

* Success: prints only the token, exit code 0. The token lasts 60 minutes, or until the app restarts.
* No key file: prints `No key file found. Start the app with APP_ENV=local first.` to the error output,
  exit code 1.
