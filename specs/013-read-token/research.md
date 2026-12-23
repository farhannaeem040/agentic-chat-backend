# Phase 0 Research: Read a token

## Decision 1: Use PyJWT to sign and verify the token

**Decision**: Add `PyJWT` (`uv add pyjwt` in `backend/`) as the one new dependency. `read_token`
calls `jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub", "role"]})`.

**Rationale**: Signing and verifying a JWT by hand (building the HMAC, comparing signatures,
parsing base64url segments, checking `exp`) is exactly the kind of code a small mistake in turns
into a real vulnerability — a timing-unsafe comparison, a missed expiry check, or an accepted
`"alg": "none"` token. `PyJWT` is the most widely used Python JWT library, actively maintained, and
already does all of this correctly. The spec's own Assumptions name this as the one new package.

**Alternatives considered**:
- *Hand-written HMAC check*: rejected outright — this is the specific risk the spec's Assumptions
  and CLAUDE.md's security posture call out; no reason to take it on.
- *`python-jose`*: a viable alternative, but heavier (bundles its own crypto backend selection) for
  a feature that needs exactly one algorithm (HS256) and three claims.
- *`authlib`*: built for full OAuth2/OIDC flows this project does not have yet; far more surface
  than one function needs.

## Decision 2: `read_token` lives in a new `gateway/` layer, not `api/` or `policy/`

**Decision**: Create `backend/app/gateway/__init__.py` and `backend/app/gateway/token.py`. Add
`"gateway": ["core"]` to `ALLOWED_TARGETS` in `backend/tests/test_layer_rules.py`, and add
`gateway/` to the Folders line in `CLAUDE.md`. Nothing is given permission to import `gateway` yet
— `api` does not gain `gateway` in `ALLOWED_TARGETS` in this feature; that is feature 2b's job, per
the spec's own out-of-scope list.

**Rationale**: `CLAUDE.md` keeps `api/` to "routes only" — a route file calling a JWT library and
building its own error-handling directly would break that line, and `read_token` is called before
a route exists at all (feature 2a adds no route). `policy/` is "permissions and limits" — a later
decision about what an already-identified caller may do — not about learning who the caller is in
the first place. `docs/overview.md` already draws "Gateway" as its own gray box, separate from both
the routes and the orchestrator, and `docs/nodes/02-gateway.md` is its own node document, the same
pattern every other layer (`tools/`, `policy/`, `safety/`, `llm/`) follows before it exists. A new
top-level layer matches that pattern exactly, and the layer-rule test (`012-feature-layer-rules`)
was written generically by folder name specifically so a new layer like this one is one new table
entry, not a new kind of check.

**Alternatives considered**:
- *Inside `api/`*: rejected — contradicts "routes only" and the feature adds no route.
- *Inside `policy/`*: rejected — conflates "who is this" with "what may they do," two different
  rules (GW-1/GW-2 vs. the later permission-check feature, 8).
- *Inside `core/`*: rejected — `core/` is described as "config, logging, masking," cross-cutting
  utilities with no project-specific identity concept; `gateway/` is specific to this one node.

## Decision 3: No Docker Compose change is needed

**Decision**: `backend/docker-compose.yml`'s `app` service already has `env_file: .env`, which
loads every key `backend/.env` holds, not a hand-picked list. Adding `JWT_SECRET` to `.env` makes
it available inside the container automatically. No line in `docker-compose.yml` is touched.

**Rationale**: Confirmed by reading the existing file (`app.env_file: .env`); the two values it
does override (`POSTGRES_HOST`, `POSTGRES_PORT`, under `environment:`) are overridden for a
container-networking reason that does not apply to a secret like `JWT_SECRET` — it is the same
value inside the container as on the host, so no override is needed.

## Decision 4: `TokenRejected` is raised with `from None`, after one fixed message

**Decision**: Every raise site writes `raise TokenRejected("token rejected") from None`. The
original `jwt.InvalidTokenError` (or the `TypeError`/`ValueError` from the explicit `None`/empty
and `sub`/`role`-shape checks) is never attached as the new exception's cause.

**Rationale**: Without `from None`, Python keeps the original exception as `__context__` and shows
it in any printed traceback. PyJWT's own exception messages do not quote the secret, but some
(like a `DecodeError` for a malformed string) can echo back fragments of the bad input. `from None`
guarantees the one thing the spec requires (FR-007) holds no matter what the underlying library
ever puts in its own exception text — the fixed string `"token rejected"` is the only thing a
caller, a log, or a developer's console can ever see.

## Decision 5: Explicit checks before and after `jwt.decode`, not one broad `except Exception`

**Decision**: `read_token` has three explicit stages, each raising `TokenRejected` on failure:
1. Before decoding: `token` is `None` or an empty string → reject immediately (a plain `if`, no
   library call yet). Confirmed by hand: PyJWT itself already turns both into its own
   `DecodeError` (`None` → "Invalid token type. Token must be a `<class 'bytes'>`"; `""` → "Not
   enough segments"), so the one `except jwt.InvalidTokenError` below would also catch them — this
   guard is kept anyway so the two cases the spec calls out by name (FR-005) never depend on
   reading PyJWT's own internal message, and so a caller passing `None` never needs to reach the
   library at all.
2. Decoding: one `try`/`except jwt.InvalidTokenError` around the single `jwt.decode(...)` call.
   `jwt.InvalidTokenError` is the base class PyJWT itself uses for every validation failure this
   feature needs to catch — expired (`ExpiredSignatureError`), wrong signature
   (`InvalidSignatureError`), wrong/absent algorithm (`InvalidAlgorithmError`, including an
   unsigned "none" token), and a missing required claim (`MissingRequiredClaimError`, which is how
   `options={"require": [...]}` reports an absent `exp`, `sub`, or `role`) — so one `except` clause
   covers every case in FR-005 without naming each subclass.
3. After decoding: `sub` and `role` are each checked to be present, a `str`, and non-empty with a
   plain `if isinstance(...)` / `if not ...` chain — PyJWT itself never checks the *type* of a
   claim's value, only whether the key exists, so a token whose `sub` is a number or whose `role`
   is `""` would otherwise pass `jwt.decode` silently.

**Rationale**: Matches CLAUDE.md's "no clever one-liners" rule and keeps each failure reason
readable as a plain `if`, while still collapsing every case down to the one `TokenRejected` the
spec requires (FR-006) — the three stages are an internal reading aid, not three different public
outcomes.

## Decision 6: `test_settings_sync.py` needs no change

**Decision**: `backend/tests/test_settings_sync.py` is left untouched.

**Rationale**: It already compares every `Settings` field's `validation_alias` against every key
`backend/.env.example` lists, generically, by iterating `Settings.model_fields.values()` and
parsing `.env.example`'s own lines — it names no setting by name. Once `jwt_secret` is added to
`Settings` with `validation_alias="JWT_SECRET"`, and `JWT_SECRET` is added to `.env.example`, this
existing test covers the new setting automatically; writing to it would only duplicate what it
already does.
