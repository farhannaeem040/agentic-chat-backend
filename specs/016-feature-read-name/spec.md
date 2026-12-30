# Feature Specification: Read name, role and language

**Feature Branch**: `016-feature-read-name`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Feature 4a, read name, role and language from the token. Roadmap row 4a, node file docs/nodes/02-gateway.md. Today the gateway reads only sub and role from the token (HS256 with JWT_SECRET). Change it so a verified token also gives the user's name and language, and so all of them reach the graph state. Token claims: sub (user id), name, role and exp are required. language is optional, 'en' or 'ar'. If it is missing, it becomes 'en'. Any other value gets 401. A token with no name, or an empty name, gets 401 with the same plain message as other bad tokens. Rules: the user id, name, role and language come only from the verified token, never from the request body and never from the model. A missing, expired or wrongly signed token is still refused, exactly as today. Keep HS256 for now; RS256 is feature 4b. State: AgentState gets three new fields: user_name, role and language. The chat route and chat service pass them from the token into the state. Nothing in the graph uses them yet. Logging: at INFO level and above, logs must not contain the name or any message text. Tests cover a valid token with language 'ar', a valid token without language, a token without name, a token with language 'fr', and a request body that tries to set its own user_name or role."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A genuine token carries the caller's whole identity (Priority: P1)

Today a verified token only tells the project who the caller is (`cus_8812`) and what role they
hold (`customer`). The project also needs to know the caller's name, so it can be used later (for
example, in a reply), and the caller's language, so later features can answer in the right
language. This story extends the one existing way of learning who the caller is, so that reading a
genuine token now returns the caller's full identity — user id, name, role and language — with the
same certainty as before.

**Why this priority**: Every later feature that greets the caller by name or answers in their
language depends on this value reaching the state. Nothing downstream can use a name or a language
that the gateway never produced.

**Independent Test**: Build a token, signed with the project's configured secret, carrying user id
`cus_8812`, name `Sara Khan`, role `customer` and language `ar`, and confirm reading it returns
exactly that user id, name, role and language.

**Acceptance Scenarios**:

1. **Given** a token signed with the project's configured secret, carrying user id `cus_8812`, name
   `Sara Khan`, role `customer`, language `ar` and a future expiry, **When** the token is read,
   **Then** the result gives user id `cus_8812`, name `Sara Khan`, role `customer` and language
   `ar`.
2. **Given** a token that is otherwise genuine and complete but carries no language claim at all,
   **When** the token is read, **Then** the result gives language `en`, as if the caller had asked
   for English.

---

### User Story 2 - A token missing a name, or claiming an unsupported language, is refused (Priority: P2)

A token that passes every check the project already makes (valid signature, not expired, has a
user id and a role) but has no name, or has an empty name, must still be refused — a caller's name
is now as essential to a genuine token as their user id or role. Likewise, a token that names a
language the project does not yet support (anything other than `en` or `ar`) must be refused,
rather than silently accepted with an unsupported value or silently corrected to a guess.

**Why this priority**: This is what keeps the new claims trustworthy. Accepting a token with no name
would let a nameless caller through; accepting an unsupported language would let later features
receive a value they were never built to handle.

**Independent Test**: Attempt to read a token that is otherwise genuine but has no name, and a
second token that is otherwise genuine but gives language `fr`, and confirm both are refused the
same single way every other bad token is refused today, with no identity produced from either.

**Acceptance Scenarios**:

1. **Given** a token that is otherwise genuine and complete but has no name claim, whose name is an
   empty string, or whose name is not text at all (for example a number), **When** the token is
   read, **Then** it is refused the same way a missing, expired or wrongly signed token is refused
   today, and no identity is produced.
2. **Given** a token that is otherwise genuine and complete but whose language claim is anything
   other than `en` or `ar` (for example `fr`), **When** the token is read, **Then** it is refused
   the same way, and no identity is produced.

---

### User Story 3 - The caller's whole identity reaches the rest of the turn (Priority: P3)

Once a token has been read, every part of the caller's identity that the gateway now learns — user
id, name, role and language — must reach the place that carries information through the rest of
the turn, so that later features can read the name or the language without re-reading the token
themselves. Nothing acts on the name or the language yet; they only need to arrive.

**Why this priority**: Learning the name and language is pointless if they stop at the gateway. This
is what makes the new claims usable by any later feature, without those features needing to touch
token-reading logic themselves.

**Independent Test**: Send a chat request with a valid token carrying a name, a role and a language,
and confirm the turn's carried-forward information holds that exact name, role and language, with
no change in the chat reply's behavior.

**Acceptance Scenarios**:

1. **Given** a chat request with a valid token carrying name `Sara Khan`, role `customer` and
   language `ar`, **When** the request is handled, **Then** the information carried through the
   rest of the turn holds name `Sara Khan`, role `customer` and language `ar`.
2. **Given** a chat request whose body also tries to set its own caller name or role, **When** the
   request is handled, **Then** the body's values are ignored entirely, and the name and role that
   reach the rest of the turn come only from the verified token.

---

### Edge Cases

- What happens when the token has a name field that is present but set to an empty string, or set
  to something that is not text at all (for example a number)? Both are refused the same way as a
  missing name (User Story 2); "present but empty" or "present but the wrong type" are not treated
  as good enough.
- What happens when the token's language claim is present but is not text at all (for example a
  number) or is `"EN"` / `"AR"` in different case? It is refused; only the exact values `en` and
  `ar` are accepted.
- What happens when the token has no language claim at all, as opposed to an empty one? No claim at
  all defaults to `en` (User Story 1); an empty string is a different, invalid value and is refused
  like any other unsupported language.
- What happens when a request's body includes its own `user_name` or `role` fields? They are
  silently ignored; the identity that reaches the rest of the turn always comes from the verified
  token alone, never from the body.
- What happens when the token is missing, expired, or signed with the wrong secret? It continues to
  be refused exactly as it is today; nothing about today's refusal behavior changes.
- What happens to the caller's name anywhere this feature logs something at INFO level or above? It
  never appears, and neither does any other message text, matching the project's existing logging
  rule.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST extend its one existing way of reading a verified token so that,
  when the token is genuine and complete, it returns the caller's user id, name, role and
  language, not only the user id and role it returns today.
- **FR-002**: A token's name, role and language MUST come only from the token's own claims. None of
  the four identity values (user id, name, role, language) MAY be read from, or influenced by, the
  request body or any other part of the caller's request, or by the model.
- **FR-003**: A token MUST be accepted only when it carries a non-empty name, in addition to every
  check already required today (genuine signature, not expired, has a user id, has a role). A
  token with no name claim, with a name that is an empty string, or with a name that is not text
  at all (for example a number), MUST be refused.
- **FR-004**: A token's language claim is optional. When it is absent entirely, the caller's
  language MUST be treated as `en`. When it is present, it MUST be exactly `en` or exactly `ar`;
  any other value (including different casing, other text, or a non-text value) MUST be refused.
- **FR-005**: Every refusal introduced by this feature (no name, empty name, unsupported language)
  MUST be reported the same single way every other bad-token case is refused today, so calling code
  and callers cannot distinguish a missing-name refusal from an expired-token refusal.
- **FR-006**: Every refusal behavior that exists today (missing token, expired token, wrong
  signature, no user id, no role) MUST continue to work exactly as it does today; this feature only
  adds new required and optional claims, it does not relax or change any existing check.
- **FR-007**: Once a token has been read successfully, the caller's user id, name, role and
  language MUST all reach the information that is carried through the rest of that turn, so that
  later parts of the turn can read them without reading the token again.
- **FR-008**: Nothing in this feature's scope MUST act on the name or the language beyond making
  them available in the turn's carried-forward information; no reply, prompt, or decision in this
  feature changes based on their value.
- **FR-009**: Nothing this feature logs at INFO level or above MUST contain the caller's name or any
  message text, matching the project's existing logging rule.
- **FR-010**: This feature's tests MUST run fully offline, using tokens built and signed the same
  way a real one would be, with no database and no model provider needed.

### Key Entities

- **Caller identity**: What a genuine, complete token now establishes about who is making a
  request — a user id, a name, a role, and a language. It exists only once every required check
  (signature, expiry, user id, role, name, and — when present — a supported language) has passed.
- **Turn's carried-forward information**: The information that travels through the rest of a single
  request's handling once the caller's identity is known. This feature adds the name and the
  language to what it already carries (the user id and the role), so later features can read them
  without re-reading the token.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A token correctly signed for the project's own example customer, carrying a name and
  a language, is read with the same correct user id, name, role and language, every time.
- **SC-002**: A token that is otherwise genuine but has no name, an empty name, or a name that is
  not text at all (for example a number), is refused every time it is tried, the same way any
  other bad token is refused today, with no identity produced.
- **SC-003**: A token that is otherwise genuine but names an unsupported language is refused every
  time it is tried, with no identity produced.
- **SC-004**: A token that is otherwise genuine and omits the language claim entirely always
  results in a caller language of `en`, with no manual step involved.
- **SC-005**: A request whose body attempts to set its own caller name or role never changes the
  name or role that reaches the rest of the turn; those values always come from the token alone.
- **SC-006**: The full set of checks above is proven by an automated, offline run that needs no
  database and no model provider, and every test that passed before this feature continues to
  pass.

## Assumptions

- This feature extends the single existing token-reading capability from feature 2a (and the
  chat-route wiring from feature 2b) rather than adding a second, separate one; the project already
  has exactly one place that reads a token, and this feature adds claims to that same place.
- The two supported language values are exactly `en` and `ar`, matching the feature description;
  no other language is in scope for this feature, and adding one later is a separate feature's
  concern.
- "The same plain message as other bad tokens" means every refusal this feature introduces is
  indistinguishable from the project's existing single refusal outcome — there is no new, more
  specific error for a missing name or an unsupported language.
- The turn's carried-forward information already exists (it is what the chat route and chat service
  build from today's user id and role); this feature adds the name and language to it without
  changing how user id and role already reach it.
- Nothing outside this feature's own scope reads the new name or language values yet; later
  features (for example, a reply that greets the caller by name, or one that answers in the
  caller's language) are expected to use them, but building that use is explicitly out of scope
  here.
- Signing remains HS256 with the project's existing configured secret; switching to RS256 is
  feature 4b and is explicitly out of scope here.
