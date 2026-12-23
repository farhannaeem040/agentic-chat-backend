# Feature Specification: Protect the chat route

**Feature Branch**: `014-protect-chat-route`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Feature 2b, Protect the chat route (docs/nodes/02-gateway.md, rules GW-2 and GW-5). Keep it as small as possible. One dependency, one route change, tests. A small function that reads the Authorization header, expects the form 'Bearer <token>', calls read_token from feature 2a's gateway, and returns the verified caller. A missing header, a scheme other than Bearer, an empty token, or a rejected token all give 401 with the plain body {\"detail\": \"Unauthorized\"} and the header WWW-Authenticate: Bearer. The response never contains the token, the secret, or the reason it was refused. POST /api/v1/chat uses it: a request with no valid token is refused with 401 before the message is validated or anything else runs (an empty body without a token gets 401, not 422). The user id for the agent comes only from the verified token's own identity; the fixed 'anonymous' placeholder is removed. The role is read but not used yet, kept for feature 4 (context builder). A user id in the request body is still rejected with 422 (extra fields forbidden), as in feature 1d3. GET /healthz and GET /readyz stay open with no token. Closes the open item from feature 2a's analyze report: this feature's tests prove the user id is never read from the request body, now that a route exists. Out of scope: rate limiting (2c), the daily budget (feature 15), putting the role into the agent state, refresh or login, new packages, Docker changes."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A caller with a valid token reaches the agent, under their own identity (Priority: P1)

A caller who presents a genuine, signed token gets the same successful chat reply the route has
always given — but now the agent runs under that caller's own verified identity, never a fixed
placeholder shared by everyone.

**Why this priority**: This is the feature's entire reason to exist: once this works, every later
feature that needs to know "whose request is this" (permissions, approvals, history) has
something real to build on, instead of one shared placeholder identity.

**Independent Test**: Send the project's own refund-dispute message to the chat endpoint with a
valid token for the project's own example customer, and confirm the call still succeeds with the
existing placeholder reply, with the agent now run under that caller's own user id.

**Acceptance Scenarios**:

1. **Given** a request carrying a valid, signed token for a real caller, **When** that request is
   sent to the chat endpoint with an otherwise-valid message, **Then** the call succeeds with the
   same reply as before this feature, and the agent is run using that caller's own verified user
   id, not a fixed placeholder.

---

### User Story 2 - A caller with no valid token is refused before anything else runs (Priority: P2)

A caller who sends no token, the wrong kind of token, or a token that fails verification never
reaches the chat agent at all — the refusal happens first, before the request's own body is even
looked at, so a bad or missing token can never be mistaken for a bad message.

**Why this priority**: This is the feature's entire safety point. If body validation ran first, an
attacker could learn things about what the endpoint expects before ever presenting a token; worse,
a request could slip through to the agent under no verified identity at all.

**Independent Test**: Send a request with no `Authorization` header at all, one with a
non-`Bearer` scheme, one with an empty token, one with an expired or otherwise invalid token, and
one with a completely empty request body and no token — confirm every one of these is refused the
same way, before the chat agent ever runs, and that an empty body with no token is refused for its
missing token, not for its missing message.

**Acceptance Scenarios**:

1. **Given** a request with no `Authorization` header, a header using a scheme other than
   `Bearer`, an empty token, or a token that fails verification (expired, wrongly signed, or
   malformed), **When** that request is sent to the chat endpoint, **Then** it is refused with the
   same fixed, plain refusal, and the chat agent never runs.
2. **Given** a request with a completely empty body and no token, **When** it is sent to the chat
   endpoint, **Then** it is refused for its missing token — the same way as every other case in
   this story — not for its missing message.
3. **Given** any of the refusals above, **When** the response is inspected, **Then** it contains
   neither the token, the project's configured secret, nor any detail about why the token was
   refused.

---

### User Story 3 - A caller can never set their own user id, even with a valid token (Priority: P3)

A caller who presents a genuine token but also tries to add a user id (or any other extra field)
to the request body is still rejected outright — a valid token changes nothing about the rule,
already in place since feature 1d3, that the request body may never carry an identity of its own.

**Why this priority**: This closes the one open item flagged when feature 2a was reviewed: with no
route yet, that rule could only be asserted by design, not proven by a real request. This story
proves it, now that a real, protected route exists.

**Independent Test**: Send a request with a valid token whose body also contains an extra field
attempting to set a user id, and confirm it is rejected the same way feature 1d3 already rejects
any other extra field — regardless of the token being otherwise valid.

**Acceptance Scenarios**:

1. **Given** a valid token and a request body containing an extra field (for example, an attempted
   user id), **When** that request is sent to the chat endpoint, **Then** it is rejected the same
   way as any other invalid body, and the chat agent never runs.

---

### Edge Cases

- What happens when the `Authorization` header is present but has no recognizable scheme at all
  (for example, just a token with no `Bearer` prefix)? Refused the same way as a missing header.
- What happens when the header reads `Bearer` followed by nothing, or only whitespace? Refused the
  same way as an empty token.
- What happens when the token is well-formed but has expired, or was signed with the wrong secret?
  Refused the same way as every other failed-verification case — this feature adds no new kind of
  check beyond what feature 2a's token verification already performs.
- What happens to `GET /healthz` and `GET /readyz`? Both remain reachable with no token at all —
  this feature protects only the chat endpoint.
- What happens to the token's role once it is read? It is read as part of verifying the request,
  but this feature does not pass it to the agent or use it for any decision — feature 4 (context
  builder) is where the role is first put to use.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The chat endpoint MUST require every request to carry a token proving who the
  caller is, verified the same way feature 2a already verifies a token, before the request is
  otherwise handled.
- **FR-002**: A request with a missing authorization header, a header whose scheme is not the
  project's one recognized scheme, an empty token, or a token that fails verification MUST be
  refused, every one of these cases refused in the exact same way as the others.
- **FR-003**: The refusal in FR-002 MUST happen before the request's body is read, parsed, or
  validated in any way — a request with no valid token MUST be refused for its missing token even
  when its body is itself empty or otherwise invalid, never mistaken for a body-validation
  failure.
- **FR-004**: The refusal in FR-002 MUST NOT contain the original token, the project's configured
  secret, or any detail about which specific check failed — only one fixed, plain outcome, the
  same every time.
- **FR-005**: Once a request's token is verified, the chat agent MUST be run using only that
  caller's own verified user id — never a fixed placeholder shared by every caller, and never a
  value read from, or influenced by, the request body.
- **FR-006**: The token's role MUST also be read while verifying the request, but this feature
  MUST NOT pass it to the agent, store it, or use it to make any decision — it is read and held
  only so a later feature (the context builder) can use it.
- **FR-007**: A request body containing any field other than the message (for example, an
  attempted user id) MUST still be rejected, exactly as it already is since feature 1d3, regardless
  of whether the request's token is valid.
- **FR-008**: The project's two existing health and readiness checks MUST remain reachable with no
  token at all — this feature's requirement to carry a verified token applies to the chat endpoint
  only.
- **FR-009**: Every response from the chat endpoint — successful, refused for an invalid token, or
  rejected for an invalid body — MUST continue to carry the project's existing request-tracking
  identifier, unchanged from feature 1d3.
- **FR-010**: This feature MUST NOT add rate limiting, a daily usage budget, use of the token's
  role by the agent, a login or token-refresh flow, any new third-party package, or any change to
  how the project is built or run in Docker.

### Key Entities

- **Verified caller**: The user id (and, read but unused, the role) learned from a request's own
  token once it has passed every check feature 2a already defines. Replaces the fixed placeholder
  identity used by every chat request before this feature.
- **Unauthorized refusal**: The one outcome for every case in FR-002 — a fixed, plain response
  that never varies by which check failed, and never carries the token or the project's secret.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A request carrying a valid token succeeds exactly as before this feature, every
  time, with the agent run under that request's own caller, not a shared placeholder.
- **SC-002**: Every shape of missing or invalid token described in FR-002 is refused before the
  chat agent ever runs, every time — including when the request's body is itself completely
  empty, which is still refused for its token, not its body.
- **SC-003**: Inspecting any refusal from SC-002 never turns up the original token, the project's
  configured secret, or which specific check caused the refusal.
- **SC-004**: A request with a valid token that also tries to set its own user id in the body is
  still rejected every time — proving, with a real request for the first time, that the project's
  standing rule (a user id never comes from the request body) holds end to end.
- **SC-005**: The project's two existing health and readiness checks keep succeeding with no token
  supplied, every time.
- **SC-006**: The entire set of checks above is proven by an automated, offline run, needing no
  live database connection and nothing beyond what the existing chat route already requires.

## Assumptions

- The one recognized authorization scheme is the literal word `Bearer`; a header using any other
  scheme name is refused the same way as a missing header. Matching is exact, not case-insensitive
  — the simplest rule that satisfies the feature description, with no caller in this project ever
  needing a different casing.
- The fixed refusal body and header named in the feature description — a JSON body of exactly
  `{"detail": "Unauthorized"}`, and a `WWW-Authenticate: Bearer` response header — are adopted
  as the one, unvarying shape for every case in FR-002; no later feature needs a different shape
  to add rate limiting (feature 2c) or a daily budget (feature 15), since both are separate checks
  with their own distinct responses.
- The function that reads the header, verifies the token, and produces the verified caller is new
  code added for this feature, kept in the project's routing layer (alongside the chat route
  itself) rather than inside feature 2a's `gateway` layer — the gateway layer only ever reads a
  token string and knows nothing about HTTP, headers, or responses; reading an HTTP header and
  shaping a 401 response is routing-layer work. This also means the project's own layer rule needs
  one small update: the routing layer may now depend on the gateway layer, exactly as the gateway
  layer is built to be depended on. The exact file this lives in is an implementation choice for
  the planning phase.
- The chat agent's own entry point gains a way to receive the caller's verified user id as an
  argument, replacing the fixed placeholder it used before this feature; the exact shape of that
  change is an implementation choice for the planning phase, not a product decision.
- This feature closes the one open item noted when feature 2a was reviewed (its analysis report):
  with no route yet at that time, "the user id is never read from the request body" (feature 2a's
  FR-002) and the project's standing GW-5 rule could only be true by construction, not proven by a
  real request. User Story 3 and SC-004 are exactly that proof, now that a protected route exists.
- Every check in this feature reuses feature 2a's existing token verification unchanged — an
  expired token, a wrongly signed token, a malformed token, and every other case feature 2a already
  refuses all surface here as the same one refusal (FR-002); this feature defines no new way for a
  token to be judged invalid.
