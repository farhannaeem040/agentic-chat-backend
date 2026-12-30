# Feature Specification: Sign tokens with RS256

**Feature Branch**: `017-rs256-tokens`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Feature 4b, sign tokens with RS256. Roadmap row 4b, node file docs/nodes/02-gateway.md. Tokens are signed with a private key and checked with a public key. In local and test, a key pair is made at startup. In prod, the app refuses to start without JWT_PUBLIC_KEY. The claims, the 401 response and the rate limit stay as they are today. HS256 tokens are no longer accepted. In local only, the app saves the private key to a git-ignored file, so a small script outside the app can use it to make a test token. JWT_SECRET is removed completely, including from backend/.env.example and the developer's backend/.env, so no old HS256 path is left."

**Rules delivered**: GW-1 (how a token is signed) and GW-2 (a bad token gets 401) in `docs/nodes/02-gateway.md`. GW-3 and GW-5 must keep working unchanged.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Only tokens signed with the private key are accepted (Priority: P1)

Today one shared secret both makes and checks tokens, so anyone who can check a token can also
forge one. With a key pair, the service that logs people in keeps the private key, and this
project needs only the public key. The public key can check a token but cannot make one.

**Why this priority**: This is the feature. Everything else supports it.

**Independent Test**: Sign a token for `cus_8812` with the private key and confirm it is accepted
with the same user id, name, role and language as today. Sign the same claims in any other way and
confirm the token is refused.

**Acceptance Scenarios**:

1. **Given** a complete, unexpired token signed with the matching private key, **When** the refund
   message is sent to the chat route, **Then** the reply is the same as today and the caller's user
   id, name, role and language come from the token.
2. **Given** a token signed the old way, with a shared secret (HS256), **When** it is sent, **Then**
   it is refused with the same 401 as any other bad token.
3. **Given** a token signed with a different private key, **When** it is sent, **Then** it is refused
   with the same 401.
4. **Given** a token that uses the public key's own text as if it were a shared secret, **When** it is
   sent, **Then** it is refused with the same 401.
5. **Given** a correctly signed token with a missing or bad claim, or one that has expired, **When**
   it is sent, **Then** it is refused exactly as it is today.

---

### User Story 2 - Production never starts without a usable public key (Priority: P2)

In production the public key comes from the `JWT_PUBLIC_KEY` setting. If it is missing or unusable,
the app must stop at startup and say so. It must never make its own key pair there, because then it
would refuse every real token.

**Why this priority**: A wrong setup should be found when the app is deployed, not when the first
customer is refused.

**Independent Test**: Start the app as `prod` without the key, then with an unusable value, and
confirm both stop with an error naming `JWT_PUBLIC_KEY`. Start it with a good key and confirm a token
signed with the matching private key is accepted.

**Acceptance Scenarios**:

1. **Given** `prod` and a missing or empty `JWT_PUBLIC_KEY`, **When** the app starts, **Then** it stops
   with an error that names `JWT_PUBLIC_KEY`.
2. **Given** `prod` and a value that is not a usable public key, **When** the app starts, **Then** it
   stops with an error that names `JWT_PUBLIC_KEY` and does not show the value.
3. **Given** `prod` and a good public key, **When** the app starts, **Then** it makes no key pair,
   writes no key file, and accepts tokens signed with the matching private key.

---

### User Story 3 - A developer can make a test token locally (Priority: P3)

In `local` the app makes a new key pair each time it starts, so no key setup is needed. It saves the
private key to a file that git ignores. A small script reads that file and prints a token the running
app accepts, so the developer can call the chat route by hand.

**Why this priority**: Without this, the private key exists only inside the running app and nobody can
make a token to try the route. The automated tests do not depend on it.

**Independent Test**: Start the app as `local`, run the script, and use the printed token to send the
refund message. Confirm the reply is 200. Confirm git does not list the key file.

**Acceptance Scenarios**:

1. **Given** the app is running as `local`, **When** the developer runs the script with no options,
   **Then** it prints one token for `cus_8812`, `Sara Khan`, role `customer`, and the running app
   accepts it.
2. **Given** the key file does not exist, **When** the script is run, **Then** it prints a plain
   message saying to start the app in `local` first, and makes no token.
3. **Given** the app has made the key file, **When** the developer checks git, **Then** the file is
   not listed.
4. **Given** the app starts as `test`, **When** startup finishes, **Then** a key pair exists in memory
   only and no key file has been written.

---

### Edge Cases

- **The local app restarts**: a new key pair replaces the old one and the key file is overwritten.
  Tokens made before the restart get 401, and the developer runs the script again.
- **The key file cannot be written**: the app still starts and logs a plain warning without any key
  text. Only the script is affected.
- **`JWT_PUBLIC_KEY` is set in `local` or `test`**: it is ignored. Those environments always use the
  pair made at startup.
- **A private key is pasted into `JWT_PUBLIC_KEY` by mistake**: in `prod` the app refuses to start, as
  for any other unusable value, and the value is not shown.
- **An old `JWT_SECRET` line is still in someone's `.env`**: it has no effect.
- **An unsigned token**: refused with the same 401, as today.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The app MUST accept a token only when it was signed with RS256 by the private key that
  matches the app's public key.
- **FR-002**: The app MUST refuse every token signed in any other way, including HS256, an unsigned
  token, a different private key, and the public key's text used as a shared secret.
- **FR-003**: The claims and their rules MUST stay as they are today: `sub`, `name`, `role` and `exp`
  required, `language` optional (`en` or `ar`, default `en`).
- **FR-004**: Every refused token MUST get the same 401 response as today, with nothing that shows
  which check failed.
- **FR-005**: The rate limit, and the order of checks (401, then 429, then 422), MUST NOT change.
- **FR-006**: In `prod`, the app MUST take the public key from `JWT_PUBLIC_KEY`, and MUST stop at
  startup with an error naming that setting when it is missing, empty or not a usable RSA public key. Usable
  means PEM format and at least 2048 bits.
- **FR-007**: In `prod`, the app MUST NOT make a key pair, need a private key, or write a key file.
- **FR-008**: In `local` and `test`, the app MUST make a new key pair at each startup and check tokens
  with it. `JWT_PUBLIC_KEY` MUST NOT be needed there, and is ignored if set.
- **FR-009**: In `local` only, the app MUST save the private key to one fixed file, replacing any
  earlier one. The file MUST be ignored by git and left out of the Docker image.
- **FR-010**: If that file cannot be written, the app MUST still start and MUST log a plain warning.
- **FR-011**: The project MUST include a small script, separate from the app, that reads the key file
  and prints a token the running `local` app accepts. With no options it uses the project's example
  customer. The caller MUST be able to choose the user id, name, role and language.
- **FR-012**: When the key file is missing, the script MUST say so plainly and make no token.
- **FR-013**: `JWT_SECRET` MUST be removed from the settings, the code, the tests, `backend/.env.example`,
  the README and the developer's own `backend/.env`. No other line in `backend/.env` may change, and
  its values MUST NOT be displayed.
- **FR-014**: `JWT_PUBLIC_KEY` MUST be listed in `backend/.env.example` with an explanation and no real
  key, and added to the developer's `backend/.env`, so both files keep the same setting names.
- **FR-015**: No log line or error, at any level, may contain a private key, a token or the value of
  `JWT_PUBLIC_KEY`. The script's own printed token is the one intended output.
- **FR-016**: All tests MUST run offline, with no database, no model provider and no key prepared by
  hand.
- **FR-017**: `docs/nodes/02-gateway.md` MUST describe the new signing rule in place of the shared
  secret.

### Key Entities

- **Private key**: Makes tokens. In `prod` it belongs to the login service and never reaches this
  project. In `local` and `test` the app makes a throwaway one.
- **Public key**: Checks tokens and cannot make them. It is not a secret.
- **Local key file**: The throwaway private key from the latest `local` start, used only by the script.
- **Token**: The same claims as today. Only the way it is signed changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every correctly signed, complete token gives the same user id, name, role and language
  as before this feature.
- **SC-002**: Every token signed in one of the other ways listed in FR-002 is refused, and all the
  refusals look the same to the caller.
- **SC-003**: Every production start with a missing or unusable public key stops before any request is
  served, with an error naming the setting.
- **SC-004**: With the app running locally, a developer can get a working test token with one command
  and no key setup.
- **SC-005**: A search of the app, tests, README and both settings files finds no use of `JWT_SECRET`,
  apart from a test that proves the old way is refused, if it needs the name.
- **SC-006**: The key file never appears in git's list of changes or in the Docker image.
- **SC-007**: The whole test suite passes offline, including every earlier behaviour that this feature
  does not change on purpose.

## Assumptions

- The login service that signs real tokens is a separate system. Changing it to RS256 and getting its
  public key happens outside this project, before the first production use.
- HS256 stops working at once. There is no period where both are accepted, because nothing is in
  production yet.
- One public key is active at a time. Key rotation, several keys and fetching keys from a web address
  are out of scope.
- The script is for the app run directly with `uv run`. Inside Docker the key file stays in the
  container, so making a token there is out of scope.
- The app runs as one process in `local`, so there is one current key pair.
- Checking RS256 may need one extra package. That is decided in the plan.
- Specs of earlier features keep their mentions of `JWT_SECRET`, as a record of what was built then.
