# Data Model: Sign tokens with RS256

No database table changes. `TokenResult` and `AgentState` do not change.

## `TokenKeys` (new dataclass, `backend/app/gateway/keys.py`)

| Field | Type | Meaning |
|---|---|---|
| `public_key` | `RSAPublicKey` | Checks every token. |
| `private_key` | `RSAPrivateKey` or `None` | The throwaway key in `local` and `test`. Always `None` in `prod`. |

One value is held in memory for the life of the app. `current_keys()` returns it, or raises a plain
error if `setup_keys()` was never called.

## What `setup_keys(settings)` does

| `APP_ENV` | Public key from | Private key in memory | Key file |
|---|---|---|---|
| `local` | new pair | yes | written, replacing the old one |
| `test` | new pair | yes | none |
| `prod` | `JWT_PUBLIC_KEY` | no | none |

## Settings

| Setting | Change | Rule |
|---|---|---|
| `JWT_PUBLIC_KEY` | added, default empty | Used only in `prod`, where it must be an RSA public key of at least 2048 bits, in PEM form. |
| `JWT_SECRET` | removed | An old line in `.env` is ignored. |

## Key file

`backend/.local/jwt_private_key.pem`: the private key as unencrypted PEM text. Throwaway, for `local`
only, ignored by git and Docker.
