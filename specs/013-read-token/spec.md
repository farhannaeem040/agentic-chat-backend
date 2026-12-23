# Feature Specification: Read a token

**Feature Branch**: `013-read-token`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Feature 2a, Read a token (docs/nodes/02-gateway.md, rules GW-1 and the refusal part of GW-2). Keep it as small as possible. One function and its tests. No route changes in this feature. A new setting JWT_SECRET (a SecretStr, required, no default), appearing in backend/.env.example and the developer's backend/.env with the same keys, never printed. One plain function that reads a signed JWT (HS256) and returns the user id (the token's sub field) and role (the token's role field). A missing token, an empty token, an expired token, a wrongly signed token, a token with no sub or no role, and a malformed string all raise one plain error class, TokenRejected, with a short plain message that never contains the token or the secret. Tests, offline, cover the valid case and every rejection case, and confirm the error message never contains the token text. The new package is PyJWT, justified because signing and checking JWTs by hand is unsafe. Out of scope: routes, middleware, 401 responses, rate limiting, the chat service, the budget check, Docker changes. The user id still must never come from the request body."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A genuine token is recognized (Priority: P1)

The project can take a token that was correctly signed for a real caller and learn, with
certainty, who that caller is and what role they hold — without trusting anything else about the
request. This is the one capability every later gateway feature (protecting the chat route, rate
limiting per user) depends on: nothing can know whose request this is until this works.

**Why this priority**: Nothing else in the Gateway can exist without this. It is the foundation,
not an enhancement.

**Independent Test**: Build a token, signed with the project's configured secret, for the
project's own example customer (user id `cus_8812`, role `customer`), and confirm reading it
returns exactly that user id and role.

**Acceptance Scenarios**:

1. **Given** a token signed with the project's configured secret, carrying user id `cus_8812` and
   role `customer` and not expired, **When** the token is read, **Then** the result gives user id
   `cus_8812` and role `customer`.

---

### User Story 2 - Every kind of bad token is refused the same safe way (Priority: P2)

A token that is missing, empty, expired, signed with the wrong secret, missing the user id or the
role, or simply not a token at all, must never produce a user id or role — and the refusal itself
must never leak the token's contents or the project's secret, even in the error a developer later
reads while debugging.

**Why this priority**: This is the entire safety point of the feature. A gateway that sometimes
trusts a bad token, or that leaks the secret or a caller's token in an error message, is worse than
having no gateway at all.

**Independent Test**: Attempt to read each of the following in turn — no token, an empty string, an
expired token, a token with no expiry, a token signed with a different secret, an unsigned token,
a token with no user id, a token with no role, a token whose user id or role is empty or not text,
and a string that is not a token at all — and confirm each one is refused the same way, and
that nothing about the refusal reveals the token text or the secret.

**Acceptance Scenarios**:

1. **Given** no token, an empty token, an expired token, a token signed with the wrong secret, a
   malformed string, a token with no user id, or a token with no role, **When** the token is read,
   **Then** the same single kind of refusal happens every time, and no user id or role is produced.
2. **Given** any of those refusals, **When** the refusal's message is inspected, **Then** it is
   short, plain, and contains neither the original token text nor the project's configured secret.

---

### Edge Cases

- What happens when the token is signed correctly but has expired? It is refused the same way as
  any other bad token (User Story 2), not treated as a special case with a different message.
- What happens when a token has no expiry? It is refused. Without this, a token with no `exp`
  field would be accepted forever, which is worse than an expired one.
- What happens when a token is unsigned, or signed with a method other than HS256? It is refused.
  Only HS256 is accepted, so a caller can never choose a weaker method for their own token.
- What happens when `sub` or `role` is an empty string, or a number? It is refused; both must be
  non-empty text.
- What happens when a token carries a user id but no role, or a role but no user id? It is refused;
  a result is only ever produced when both are present.
- What happens when the token is a string but not a JWT at all (for example, plain text, or a JWT
  with a corrupted signature segment)? It is refused the same way as every other bad token.
- What happens to the configured secret if a refusal is ever written to a log or shown to a
  developer? It never appears — not in the refusal's message, and not anywhere else this feature
  writes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST provide one capability that takes a token string and, only when
  that token is genuine and complete, returns the caller's user id and role.
- **FR-002**: The user id MUST come only from the token's own `sub` field, and the role MUST come
  only from the token's own `role` field. Neither value MAY be read from, or influenced by, the
  request body or any other part of the caller's request.
- **FR-003**: A token MUST be accepted only when it is signed with the project's own configured
  secret, uses the HS256 signing method only, and carries an expiry that has not passed. A token
  signed with any other secret, signed with any other method (including an unsigned token that
  claims no method at all), past its expiry, or carrying no expiry at all, MUST be refused. A token
  that never expires is never acceptable.
- **FR-004**: The project MUST hold the signing secret in exactly one new, required configuration
  setting, so that it is never hard-coded and never has a usable default.
- **FR-005**: The following MUST each be refused, and MUST all be refused in the same way as one
  another: a missing token, an empty token, an expired token, a token signed with the wrong
  secret, a token signed with a different method (including an unsigned one), a token with no
  expiry, a token that is not a well-formed signed token at all, a token with no `sub` field, a
  token with no `role` field, and a token whose `sub` or `role` is empty or is not text (for
  example a number).
- **FR-006**: Every refusal in FR-005 MUST be reported as one single, dedicated kind of error,
  distinguishable from any other error in the project, so that calling code can react to "this
  token was refused" as one case.
- **FR-007**: A refusal's message MUST be short and plain, and MUST NOT contain the original token
  text or the project's configured secret, under any circumstance.
- **FR-008**: This feature MUST NOT add or change any route, any middleware, any HTTP response
  behavior, rate limiting, or the chat service's placeholder user id — this capability exists but
  is not yet reachable from, or wired into, anything outside itself.
- **FR-009**: This feature's tests MUST run fully offline, using a token built and signed the same
  way a real one would be, with no network call and no real secret committed to the repository.

### Key Entities

- **Token read result**: The caller's identity learned from a genuine token — a user id and a
  role, and nothing else. It exists only when every check in FR-003 and FR-005 has already passed.
- **Token refusal**: The one outcome for every bad token described in FR-005. Carries a short,
  safe explanation and never carries the token or the secret.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A token correctly signed for the project's own example customer is read with the
  same correct user id and role, every time, with no manual step involved.
- **SC-002**: Each of the bad-token cases in FR-005 is refused every time it is tried, with
  no case ever producing a user id or role.
- **SC-003**: Inspecting the refusal from every one of those cases never turns up the
  original token text or the project's configured secret.
- **SC-004**: The full set of checks above is proven by an automated, offline run that needs no
  database and no network access.

## Assumptions

- The new setting is named `JWT_SECRET`, holds the signing secret as a required value with no
  default, and is added to `backend/.env.example` and the developer's own `backend/.env` together,
  per the project's standing settings-sync rule; its value is never written to a log.
- This capability is added as a new top-level layer, `gateway/`, alongside the project's existing
  `api/`, `services/`, `agent/`, `tools/`, `policy/`, `safety/`, `llm/`, `db/` and `core/` layers,
  rather than inside `api/` (which the project's own rules keep to routes only) or `policy/`
  (which is for permission and limit decisions, a separate concern from learning who the caller
  is). `docs/overview.md` already draws Gateway as its own box, separate from the orchestrator and
  from routes, which this mirrors. This feature only adds the layer and its one function; no other
  code is given permission to import it yet, since nothing outside this feature calls it until
  feature 2b. This is an architectural choice for the planning phase to confirm and record, not a
  product requirement.
- The one dedicated error from FR-006 is a single error type the rest of the project can catch by
  name; later specs (feature 2b, protecting the chat route) will refer to it directly, the same
  way earlier features fixed other exact names (for example, the `X-Request-ID` header) once a
  later feature needed to depend on them.
- Signing and verifying the token uses a well-reviewed, existing library rather than hand-written
  cryptographic code, since implementing JWT signing or verification by hand is an easy way to
  introduce a serious security flaw; this is the one new third-party package this feature adds.
- "Expired" follows the token's own standard expiry field, checked at the moment the token is
  read, with no grace period beyond what that check normally allows.
- Tests build their own tokens using the same signing approach this feature uses, with a fake
  secret set only for tests, so nothing in the test suite needs a database, a network call, or a
  real secret.
