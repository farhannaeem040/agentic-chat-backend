# Feature 2: Gateway

**Node:** Gateway

## Purpose
The front door. It finds out who the user is and stops abuse. This project does not do login. A token is made by another service, and the Gateway only checks it.

## Input and output
* In: an HTTP request with `Authorization: Bearer <token>`
* Out: the user id, name, role and language, placed in the request state. Or an error.

## Rules
* GW-1: The token is a JWT signed with RS256. The login service signs it with its private key, and the Gateway checks it with the public key, so this project can never make a real token. In `prod` the public key comes from `JWT_PUBLIC_KEY`, and the app refuses to start without a usable one. In `local` and `test` the app makes a new key pair at startup. The user id is the `sub` field and the role is the `role` field. The name is the `name` field (required). The language is the `language` field (optional, `en` or `ar`; defaults to `en` when absent).
* GW-2: A missing, expired or wrongly signed token gets `401` and a plain message.
* GW-3: Each user may make 20 requests a minute (a setting). The next one gets `429` with a retry time.
* GW-4: A daily token budget per user is also checked here. It is switched on in feature 16, when usage is recorded.
* GW-5: The user id is never read from the request body or from the model.

## Example
Token with `sub = "usr_1001"`, `name = "Sara Khan"`, `role = "admin"` and `language = "ar"` gives `user_id = "usr_1001"`, `user_name = "Sara Khan"`, `role = "admin"` and `language = "ar"`.

## Tests
Valid token, expired token, wrong signature, no token, no name, an unsupported language, the 21st request in a minute, and a body that tries to set `user_id`, `user_name`, `role` or `language` (ignored).

## Slices
* 2a: Read a token. GW-1 and the refusal part of GW-2, as one plain function. No route changes.
* 2b: Protect the chat route. GW-2 as a 401 response, GW-5. The placeholder `anonymous` user in the chat service is replaced here.
* 2c: Rate limit. GW-3.
* 4a: Read name, role and language from the token. GW-1 extended with `name` (required) and `language` (optional, defaults to `en`).
* 4b: Sign tokens with RS256. GW-1 changed from a shared secret to a key pair. In `local`, `backend/scripts/make_token.py` makes a test token.
* 4b2: Use the new example (`usr_1001`, role `admin`) in the code and tests. No change in behavior.
* 4c: Connection per role. See `17-query-data.md`.
* GW-4 stays in feature 16.
