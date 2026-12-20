# Feature 2: Gateway

**Node:** Gateway

## Purpose
The front door. It finds out who the user is and stops abuse. This project does not do login. A token is made by another service, and the Gateway only checks it.

## Input and output
* In: an HTTP request with `Authorization: Bearer <token>`
* Out: the user id and role, placed in the request state. Or an error.

## Rules
* GW-1: The token is a signed JWT. The secret comes from the environment. The user id is the `sub` field and the role is the `role` field.
* GW-2: A missing, expired or wrongly signed token gets `401` and a plain message.
* GW-3: Each user may make 20 requests a minute (a setting). The next one gets `429` with a retry time.
* GW-4: A daily token budget per user is also checked here. It is switched on in feature 15, when usage is recorded.
* GW-5: The user id is never read from the request body or from the model.

## Example
Token with `sub = "cus_8812"` and `role = "customer"` gives `user_id = "cus_8812"`.

## Tests
Valid token, expired token, wrong signature, no token, the 21st request in a minute, and a body that tries to set `user_id` (ignored).
