# Research: Read name, role and language

All items below were resolved from the feature description and the existing codebase; no
[NEEDS CLARIFICATION] marker remained in `spec.md`.

## Decision 1: `name` joins PyJWT's own `require` list; `language` does not

**Decision**: Add `"name"` to the existing `options={"require": ["exp", "sub", "role"]}` argument
of the one `jwt.decode(...)` call in `read_token()`, making it `["exp", "sub", "role", "name"]`.
Leave `"language"` out of that list entirely; read it afterward with
`payload.get("language", "en")`.

**Rationale**: `name` is required in every sense `sub`/`role`/`exp` already are — a token missing
it must be refused, the same way, through the same single `except jwt.InvalidTokenError` clause
feature 2a already relies on (so a missing-name token never needs a new except branch). `language`
is optional by spec (FR-004): PyJWT's `require` option has no concept of "required if present but
otherwise defaulted," so the only way to get "absent → `en`, present-and-bad → refused" is to let
PyJWT accept the token either way and check the claim's value by hand afterward.

**Alternatives considered**: Validating `name` entirely by hand, the same way `language` is,
instead of adding it to `require`. Rejected: `sub` and `role` already use `require` for "must be
present at all," with a separate hand check only for "present but empty or wrong type" (stage 3 in
`token.py`); `name` fits that exact pattern, and mixing an unnecessary second style for one claim
would make the file harder to follow (Principle 8), not easier.

## Decision 2: a present-but-invalid `language` is refused, not silently corrected

**Decision**: After `language = payload.get("language", "en")`, check
`if language not in ("en", "ar"): raise TokenRejected(...)`. An absent claim becomes exactly
`"en"`; a present claim that is not exactly `"en"` or `"ar"` — including different casing, other
languages, or a non-string value like a number — is refused, never silently coerced to `"en"` or
to a best guess.

**Rationale**: Spec FR-004 and the feature description are explicit: "Any other value gets 401."
Silently defaulting an unsupported value to `"en"` would let a caller's genuinely broken or
unsupported-language token through unnoticed, which is worse than refusing it outright — the same
reasoning feature 2a already applied to a token with no `exp` claim (refused, not treated as
"never expires").

**Alternatives considered**: Normalizing case before comparing (accepting `"EN"` or `"Ar"`).
Rejected: the spec's edge cases explicitly call out that different casing is refused, not
normalized — the token issuer is expected to send the exact value, and silently accepting
near-misses would hide a bug on that side instead of surfacing it.

## Decision 3: `api/auth.py` needs no logic change at all

**Decision**: Leave `get_current_caller()` and `enforce_rate_limit()` in
`backend/app/api/auth.py` exactly as they are — both already `return` the whole `TokenResult`
object they receive, unchanged. Only the file's header comment (its "Sample output" line) is
updated to show the new fields, since `TokenResult`'s shape changing automatically changes what
that comment should say.

**Rationale**: `get_current_caller` does `return read_token(token)` — the entire object, not a
tuple of `(user_id, role)` it reassembles itself. Adding fields to `TokenResult` in `token.py`
is therefore enough for those fields to reach `api/chat.py`'s route with zero code change one layer
up. Confirmed by reading both functions directly (see `app/api/auth.py` as it stands today) rather
than assumed.

**Alternatives considered**: None — this is a direct consequence of how feature 2b already wrote
`get_current_caller`, not a design choice this feature makes.

## Decision 4: `run_chat()`'s new parameters default so existing direct calls keep passing

**Decision**: `chat_service.run_chat()` becomes
`run_chat(message: str, user_id: str, user_name: str = "", role: str = "", language: str = "en")`.
`backend/app/api/chat.py`'s route always passes all three explicitly, from the verified
`TokenResult`; the defaults exist only so that tests calling `run_chat()` directly with just
`message`/`user_id` (for example `test_graph_is_built_once`) keep working unchanged.

**Rationale**: The feature description asks that "all existing tests still pass" without listing
`test_graph_is_built_once` among the tests to edit. Giving the three new parameters defaults that
match `AgentState`'s own field defaults keeps that test correct with no edit, while the real route
path never relies on the defaults — it always supplies the token's own values.

**Alternatives considered**: Making the three new parameters required, and updating every direct
`run_chat()` call site in the test suite to pass them. Rejected as unnecessary churn: the task
explicitly scopes test edits to `test_gateway_token.py`, `test_api_auth.py`, `test_chat_route.py`
and `test_agent_state.py` — not `test_graph_is_built_once`'s two direct calls — and a default that
matches the dataclass's own default is not a hidden or surprising fallback.

## Decision 5: bad-name and bad-language tests build raw tokens, not through the shared helper

**Decision**: `test_gateway_token.py`'s new rejection tests (no name, empty name, non-string name,
unsupported language) each build their own token with a direct `jwt.encode(...)` call, the same
way the file's existing `test_token_with_no_sub_is_rejected` and
`test_token_with_empty_role_is_rejected` already do. The shared `conftest.py` helper,
`build_valid_token()`, is only ever asked to build a *good* token (it gains `name` and `language`
parameters so callers can choose a specific language, or omit it, for the two new valid-token
cases).

**Rationale**: Matches the project's own existing pattern exactly — every other "this one claim is
bad" test in the file already hand-builds its claims dict rather than stretching the shared
"valid token" helper to also produce invalid ones. Keeping that split makes `build_valid_token()`'s
one job ("build a token that should be accepted") unambiguous.

**Alternatives considered**: Adding `name=None`/`language="fr"` override parameters to
`build_valid_token()` so every bad-claim test could use it too. Rejected: it would turn one
helper meant to produce a valid token into one that can also produce every kind of invalid one,
muddying its purpose for no real benefit over the existing one-line `jwt.encode(...)` pattern.

## Decision 6: `docs/nodes/02-gateway.md` is updated, not left silently stale

**Decision**: GW-1 in `docs/nodes/02-gateway.md` ("The user id is the `sub` field and the role is
the `role` field") is extended to also name `name` and `language`, and its Example line gains the
new claims, so the node doc still accurately describes what the Gateway now does.

**Rationale**: CLAUDE.md's constitution (Principle 1, Spec First) and the project's own working
agreement ("the documents are the source of truth... a spec points at a node file... it does not
copy it") both expect the node doc to track what the gateway actually checks, the same way feature
2c's own GW-3 line was added when rate limiting arrived.

**Alternatives considered**: Leaving the node doc untouched since the spec itself already states
the new rules. Rejected: the node doc is the thing later features and later sessions read first
(per CLAUDE.md's "Read in this order" list), and leaving GW-1 saying only "sub... and role" once
`name`/`language` are also required would make the node doc actively wrong, not merely incomplete.
