# Feature Specification: Rate limit

**Feature Branch**: `015-rate-limit`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Feature 2c, Rate limit (docs/nodes/02-gateway.md, rule GW-3). Keep it as small as possible. One class, one dependency, one setting, tests. A configurable per-user request limit (default 20 a minute, at least 1), checked after the token is verified and before the request body is validated. A user who goes over gets 429 with a plain body and a Retry-After header naming how many whole seconds to wait; the refusal never contains the token, the secret, or the user id, and carries the project's request-tracking id like every other response. A refused request does not count against the user. A request refused for a missing or invalid token does not count either; a request that passes the token check but later fails body validation still counts. The limit is per user id, independent of other users, and resets as the rolling window passes. The count lives in one process's memory only — it resets on restart and does not span more than one running instance; a shared store is a later concern, once more than one instance runs. The daily token budget (a separate, larger-scale limit) stays out of scope, deferred to feature 15. GET /healthz and GET /readyz are never limited. Out of scope: a shared store such as Redis or Postgres, the daily budget, per-IP limits, new packages, Docker changes."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A user working normally is never interrupted (Priority: P1)

A caller who sends requests at a normal pace — within the configured limit — notices nothing
different at all: every request within the limit succeeds exactly as it did before this feature
existed.

**Why this priority**: This is the baseline every other story depends on. A rate limit that
disrupts ordinary use is worse than no limit at all; proving normal use is untouched comes first.

**Independent Test**: Send the configured number of requests (the default is 20) from one verified
caller within one minute, and confirm every one of them succeeds.

**Acceptance Scenarios**:

1. **Given** a verified caller who has made fewer requests than the configured limit in the last
   minute, **When** that caller sends another request, **Then** it succeeds exactly as it would
   without this feature.

---

### User Story 2 - A caller who sends too many requests too quickly is told to slow down, and only that caller (Priority: P2)

A caller who exceeds the configured limit within one minute is refused, told in whole seconds how
long to wait, and reminded of nothing else about why — while every other caller, and the refused
request itself, are completely unaffected.

**Why this priority**: This is the entire protective point of the feature. Without it, nothing
stops one caller from overwhelming the chat endpoint; getting the refusal itself exactly right —
safe, isolated to the one caller, and never making the problem worse — is the core of what GW-3
asks for.

**Independent Test**: Send one more request than the configured limit allows from one caller
within a minute, and confirm it is refused with a wait time, that a second, different caller's own
requests still succeed without interruption, and that the refused request itself was never counted
toward anything.

**Acceptance Scenarios**:

1. **Given** a verified caller who has already reached the configured limit within the last
   minute, **When** that caller sends one more request, **Then** it is refused with a fixed, plain
   response and a wait time stated in whole seconds, at least one.
2. **Given** that same refusal, **When** a different verified caller sends their own request at the
   same time, **Then** that different caller's request succeeds, completely unaffected by the
   first caller's limit.
3. **Given** that same refusal, **When** the first caller's own request history is checked
   afterward, **Then** the refused request was never added to it — being refused does not itself
   count as a request.
4. **Given** that same refusal, **When** the response is inspected, **Then** it contains neither
   the caller's token, the project's configured secret, nor the caller's own user id.
5. **Given** a request refused earlier for a missing or invalid token (never reaching a verified
   identity at all), **When** that caller's request history is checked, **Then** it was never
   counted either — only a request that passed the token check can count toward anyone's limit.
6. **Given** a request that passed the token check but was itself rejected afterward for an
   invalid body, **When** that caller's request history is checked, **Then** it **was** counted —
   the limit is about how often a verified caller reaches the endpoint, not whether each call's
   body was well-formed.

---

### User Story 3 - A limited caller can resume once enough time has passed (Priority: P3)

A caller who was refused is not locked out forever — once a full minute has passed since their
oldest still-counted request, they can make requests again, without needing to wait for any fixed
clock boundary.

**Why this priority**: This is what makes the limit a temporary brake rather than a lockout. It
matters less than the refusal itself (User Story 2) but is what makes the refusal fair rather than
punitive.

**Independent Test**: Exhaust a caller's limit, let the full window elapse, and confirm that same
caller's next request succeeds.

**Acceptance Scenarios**:

1. **Given** a verified caller who was refused for exceeding the limit, **When** a full minute has
   passed since that caller's oldest still-counted request, **Then** their next request succeeds.

---

### Edge Cases

- What happens to `GET /healthz` and `GET /readyz`? Neither is ever subject to the limit — this
  feature applies only to the chat endpoint.
- What happens when a caller's wait time would otherwise be a fraction of a second? It is always
  reported rounded up to a whole second, and never as zero — the shortest wait a caller is ever
  told to expect is one second.
- What happens to a caller who stops sending requests entirely? Once their last counted request
  falls outside the window, nothing about them is specially tracked any longer.
- What happens when the app restarts? Every caller's count returns to zero — the count lives only
  in the running process's own memory, never written anywhere durable.
- What happens if more than one instance of the app is running at once? Each instance counts
  independently; a caller could in principle reach the configured limit against each instance
  separately. A shared count across instances is explicitly out of scope for this feature.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The chat endpoint MUST allow each verified caller up to a configured number of
  requests within any rolling one-minute window.
- **FR-002**: A request beyond that configured number, from the same caller within the same
  rolling window, MUST be refused, with a wait time stated in whole seconds, rounded up, and never
  less than one second.
- **FR-003**: A refusal under FR-002 MUST NOT itself be counted toward the caller's own limit.
- **FR-004**: A refusal under FR-002 MUST carry a fixed, plain response, and MUST NOT contain the
  caller's token, the project's configured secret, or the caller's own user id.
- **FR-005**: Every response from the chat endpoint, including a refusal under FR-002, MUST carry
  the project's existing request-tracking identifier, unchanged from every earlier feature.
- **FR-006**: The limit in FR-001 MUST be tracked per verified caller, independent of every other
  caller — one caller reaching their limit MUST NOT affect any other caller's own requests.
- **FR-007**: The limit MUST be checked only after a request's token has already been verified,
  and before its body is validated; a request refused for a missing or invalid token MUST NOT be
  counted toward anyone's limit (there being no verified caller yet to count it against).
- **FR-008**: A request that passes the token check, and is only afterward rejected for an invalid
  body, MUST still be counted toward that caller's limit — the limit answers "how often does this
  verified caller reach the endpoint," not "how many of their requests were well-formed."
- **FR-009**: `GET /healthz` and `GET /readyz` MUST remain entirely unaffected by this feature.
- **FR-010**: The configured number of requests in FR-001 MUST come from one setting, with a
  default of 20 and a required minimum of 1; this setting is not a secret and its value may be
  shown anywhere settings are otherwise shown.
- **FR-011**: This feature MUST NOT add a shared or external store for the count, the daily token
  budget described elsewhere in this project's design, a limit based on network address, any new
  third-party package, or any change to how the project is built or run in Docker.

### Key Entities

- **Caller request count**: How many times one verified caller has reached the chat endpoint within
  the current rolling one-minute window. Lives only in the running process's own memory; resets on
  restart and is never shared across more than one running instance.
- **Rate-limit refusal**: The one outcome for every case in FR-002 — a fixed, plain response and a
  whole-second wait time, never the caller's token, the project's secret, or the caller's own user
  id.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The configured number of requests (default 20) from one verified caller within one
  minute all succeed, every time.
- **SC-002**: The next request from that same caller within that same minute is refused, every
  time, with a stated wait time of at least one whole second.
- **SC-003**: A different caller's own requests succeed without interruption while another
  caller's limit is reached, every time.
- **SC-004**: Once a full minute has passed since a limited caller's oldest still-counted request,
  that caller's next request succeeds, every time.
- **SC-005**: Inspecting any refusal under SC-002 never reveals the caller's token, the project's
  configured secret, or the caller's own user id.
- **SC-006**: A request refused for a missing or invalid token never counts toward any caller's
  limit; a request that passes the token check but fails body validation does count, every time.
- **SC-007**: `GET /healthz` and `GET /readyz` keep succeeding without regard to any caller's own
  chat-endpoint request count, every time.
- **SC-008**: The entire set of checks above is proven by an automated, offline run that needs no
  real waiting (a controllable clock stands in for real time) and no live database or network
  access.

## Assumptions

- The setting is named `RATE_LIMIT_PER_MINUTE`, an integer with a default of 20 and a required
  minimum of 1, added to `backend/.env.example` and the developer's own `backend/.env` together,
  per the project's standing settings-sync rule. Unlike the project's secrets, this value is not
  sensitive and may be shown in `.env.example`, logs, or anywhere else a setting's value would
  otherwise be printed.
- The rolling window is exactly the last 60 seconds at the moment of each check, not a fixed
  clock-minute boundary — a caller is never forced to wait until a round-minute mark, only until
  enough of their own oldest requests have aged out of the window.
- The count is kept in a single new class, reused as one shared instance for the life of the
  running process — this is an implementation choice for the planning phase, not a product
  requirement, but is recorded here since the feature description names it directly. The same
  applies to using a lock (because requests can be handled on more than one thread at once) and to
  taking the current time as a replaceable input (so tests can simulate the passage of time
  without any real waiting, per SC-008) — both are implementation details, not product behavior.
- A caller with no requests left in the current window is not specially tracked afterward — an
  implementation detail (how memory is managed over a long-running process) rather than an
  observable product behavior, but recorded here since the feature description names it directly.
- This feature's own test suite needs one addition that is purely about testing infrastructure,
  not product behavior: an automatic (autouse) fixture that resets the rate limiter's state before
  every test. Without it, every existing test that sends a chat request as the project's own
  example customer would share one running count across the *entire* test session — since the
  limiter lives in one process-wide instance, exactly as this feature requires — and enough
  existing tests already send enough requests as that one example customer that some would start
  being refused with 429 partway through an unrelated test run, for a reason that has nothing to do
  with what that test is actually checking. Resetting the count before every test keeps each test
  independent of how many requests every other test happened to send first.
- A request's wait time is computed from how long remains until that caller's own oldest
  still-counted request ages out of the window, rounded up to the next whole second, with a floor
  of one second even if less than a second remains.
