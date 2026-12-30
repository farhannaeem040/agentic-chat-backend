---

description: "Task list for feature 4b, Sign tokens with RS256"
---

# Tasks: Sign tokens with RS256

**Input**: Design documents from `/specs/017-rs256-tokens/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/token-signing.md, quickstart.md

**Tests**: Required by the spec (FR-016, SC-001 to SC-007).

**Organization**: Grouped by user story. The whole suite passes at the end of every phase.

**Rules**: GW-1 and GW-2 in `docs/nodes/02-gateway.md`. GW-3 and GW-5 must not change.

**For every task**: follow the style rules in `CLAUDE.md` (a comment with an example value on each line
that does something, plain loops, full type hints). Run commands from `backend/`. Never print a value
from `backend/.env`. No test may write the real key file, `backend/.local/jwt_private_key.pem`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1, US2 or US3 from spec.md

---

## Phase 1: Setup

- [X] T001 Run `uv add "pyjwt[crypto]"`, which updates `backend/pyproject.toml` and `backend/uv.lock`.
  **Check**: `uv run python -c "import cryptography"` works, `pyproject.toml` has one `pyjwt` line, and
  `uv run pytest` passes.
- [X] T002 [P] Ignore the key folder before any code can write to it (FR-009, SC-006): add `.local/` to
  `.gitignore` and `.local` to `backend/.dockerignore`, each with its comment on the line above. In
  `backend/tests/test_dockerignore.py` add `test_dockerignore_excludes_local_keys`, in the style of the
  `.env` test.
  **Check**: `git check-ignore backend/.local/jwt_private_key.pem` prints the path, and the test passes.

---

## Phase 2: Foundational (blocks every story)

- [X] T003 Add the new setting (FR-014), keeping `JWT_SECRET` until T008:
  - `backend/app/core/config.py`: `jwt_public_key: str`, `default=""`, `validation_alias="JWT_PUBLIC_KEY"`,
    and `hide_input_in_errors=True` in `model_config` (research.md Decisions 7 and 8).
  - `backend/.env.example`: `JWT_PUBLIC_KEY=` with a comment: needed only in `prod`, not a secret, one
    line in double quotes with `\n` between the key's lines, ignored in `local` and `test`.
  - `backend/.env`: add an empty `JWT_PUBLIC_KEY=` line with a script that prints no values.
  - `backend/tests/test_config.py`: `test_settings_error_shows_no_values`. Leave out a required setting,
    give the others marker values, and assert that the error names the missing setting and contains no
    marker (FR-015).
  **Check**: the new test fails without `hide_input_in_errors` and passes with it.
  `test_settings_sync.py` passes.
- [X] T004 Create `backend/app/gateway/keys.py` (data-model.md, research.md Decision 4):
  - A dataclass `TokenKeys` with `public_key: RSAPublicKey` and `private_key: RSAPrivateKey | None`.
  - `setup_keys(settings: Settings) -> None`. For `local` and `test` it makes a new 2048 bit RSA pair and
    stores it in the module variable `_keys`. For `prod` it always raises
    `RuntimeError("JWT_PUBLIC_KEY must be an RSA public key in PEM format, at least 2048 bits")` until
    T010, so an unfinished build can never run in production.
  - `current_keys() -> TokenKeys` returns `_keys`, or raises a plain `RuntimeError` if `setup_keys()` was
    never called.
  Import only from `app.core` and packages.
  **Check**: `uv run pytest tests/test_layer_rules.py` passes.
- [X] T005 In `backend/app/main.py`, call `setup_keys(settings)` right after `setup_logging(...)`. In
  `backend/tests/conftest.py`, add `import app.main` after the environment variables are set, so the
  `test` pair exists before any test file builds a token.
  **Check**: `uv run pytest` passes. Tokens are still HS256 at this point.

**Checkpoint**: the key pair exists at startup and nothing uses it yet.

---

## Phase 3: User Story 1 - Only tokens signed with the private key are accepted (P1) 🎯 MVP

**Goal**: RS256 tokens work exactly as tokens do today, and every other kind is refused.

**Independent Test**: `uv run pytest tests/test_gateway_token.py tests/test_api_auth.py tests/test_chat_route.py`

- [X] T006 [US1] Switch signing in one change (FR-001, SC-001), because the suite cannot pass halfway:
  - `backend/app/gateway/token.py`: in `jwt.decode`, use `current_keys().public_key` and
    `algorithms=["RS256"]`. Remove the `Settings` import. Change nothing else in the checks (FR-003).
  - `backend/tests/conftest.py`: `build_valid_token()` signs with `current_keys().private_key` and
    `RS256`.
  - `backend/tests/test_gateway_token.py`, `test_api_auth.py`, `test_chat_route.py`: sign every
    existing token with the test private key and `RS256`. Each bad token keeps exactly one fault.
    - "Wrong secret" and "wrong signature" tests become "signed with a different private key".
    - The wrong algorithm test becomes `RS512` with the right private key.
    - `_assert_rejected_safely` checks that the private key's PEM text is not in the message.
    - `test_429_body_and_headers_never_contain_sensitive_values` checks the private key's PEM text in
      place of the old secret.
  **Check**: `uv run pytest` passes with no test removed. The rate limit and check order tests in
  `test_chat_route.py` keep their assertions (FR-005).
- [X] T007 [US1] Add the new refusals (FR-002, FR-004, SC-002):
  - `backend/tests/test_gateway_token.py`: `test_hs256_token_is_rejected` (complete claims, a shared
    secret) and `test_public_key_used_as_shared_secret_is_rejected` (the signature built by hand with
    `hmac`, because PyJWT refuses to make this token; research.md Decision 2).
  - `backend/tests/test_chat_route.py`: `test_hs256_token_gives_401`, using `_assert_401`.
  **Check**: all three pass. In a scratch copy with `algorithms=["RS256", "HS256"]`, both gateway tests
  must fail, because PyJWT then raises an error that is not a `TokenRejected`.
- [X] T008 [US1] Remove `JWT_SECRET` (FR-013, SC-005):
  - `backend/app/core/config.py` (the field; keep `SecretStr`, which `POSTGRES_PASSWORD` uses),
    `backend/.env.example` and `backend/tests/conftest.py`.
  - `backend/.env`: delete only the `JWT_SECRET=` line, with a script that prints no values. Confirm every
    other line is unchanged by comparing them inside the script, and print only yes or no.
  - Comments in `backend/app/gateway/token.py`, `backend/app/api/auth.py`, `backend/app/api/chat.py`,
    `backend/docker-compose.yml` and the test files.
  **Check**: `git grep -nE "JWT_SECRET|jwt_secret" -- backend` finds nothing, both settings files list the
  same names, and `uv run pytest` passes.

**Checkpoint**: the app runs with RS256 in `local` and `test`.

---

## Phase 4: User Story 2 - Production never starts without a usable public key (P2)

**Goal**: `prod` uses `JWT_PUBLIC_KEY`, or stops at startup with a clear error.

**Independent Test**: `uv run pytest tests/test_gateway_keys.py`

- [X] T009 [US2] Create `backend/tests/test_gateway_keys.py`. Keep the shared pair safe with
  `monkeypatch.setattr(keys, "_keys", keys.current_keys())` in each test that calls `setup_keys()`.
  - `prod` with an empty value, other text, a private key, an elliptic curve public key, an
    Ed25519 public key, and a 1024 bit RSA public key: each raises the exact fixed message, and the value is not in it (FR-006, FR-015).
  - `prod` with a good key, once with real line breaks and once with written `\n`: a token signed with the
    matching private key is accepted, and `current_keys().private_key` is `None` (FR-007).
  - `test` with `JWT_PUBLIC_KEY` set to another key: the setting is ignored (FR-008).
  - Two calls in `test` make two different pairs (FR-008).
  - A real start: a separate Python process runs `import app.main` with `APP_ENV=prod` and an empty
    `JWT_PUBLIC_KEY`. It exits with an error that names the setting (SC-003).
  - The same real start with a good key exits without an error, and leaves the real key file as it was
    (FR-007).
  **Check**: the good key tests, including the real start, fail before T010.
- [X] T010 [US2] In `backend/app/gateway/keys.py`, load the `prod` key: turn a written `\n` into a line
  break, call `load_pem_public_key`, then require an RSA key of at least 2048 bits. Every failure raises
  the fixed message from T004, using `from None` (research.md Decision 3).
  **Check**: `uv run pytest` passes.

**Checkpoint**: `prod` starts only with a usable key.

---

## Phase 5: User Story 3 - A developer can make a test token locally (P3)

**Goal**: one command prints a token that the running local app accepts.

**Independent Test**: `uv run pytest tests/test_make_token.py tests/test_gateway_keys.py`

- [X] T011 [US3] Save the key in `local` (FR-009, FR-010):
  - `backend/app/core/logging.py`: `log_key_file_not_saved(error_class: str)`, a warning with the class
    name only, in the style of `log_database_not_ready`.
  - `backend/app/gateway/keys.py`: a constant `KEY_FILE`, worked out from the file's own location, for
    `backend/.local/jwt_private_key.pem`. `setup_keys(settings, key_file=KEY_FILE)` writes the private key
    there as PEM text, in `local` only, making the folder if needed. On `OSError` it logs the warning and
    carries on.
  - `backend/tests/test_gateway_keys.py`, always with a temporary path: `local` writes the file and it
    matches the current pair; a second start replaces it; `test` and `prod` write nothing; a path that
    cannot be written still leaves working keys, and logs one warning with no key text.
  **Check**: the tests pass, and running them does not create or change the real key file.
- [X] T012 [US3] Create `backend/scripts/make_token.py` as in contracts/token-signing.md: the options and
  defaults, a 60 minute expiry, only the token on the normal output, and the fixed message with exit code
  1 when the key file is missing (FR-011, FR-012, SC-004). It must not import `app`. Start it with a header
  comment: workflow, sample command, sample output.
  **Check**: `uv run python scripts/make_token.py --help` lists the four options.
- [X] T013 [US3] Create `backend/tests/test_make_token.py`. Import the script as a module and call its
  main function. Replace its path constant with a temporary path using `monkeypatch`, because the script
  has no option for the path:
  - The script's own path constant, before it is replaced, equals `KEY_FILE` in `keys.py`.
  - With a temporary key file from a `local` `setup_keys()`, the default token gives `cus_8812`,
    `Sara Khan`, `customer` and `en` through `read_token()`, and it expires in 60 minutes.
  - All four options reach the token.
  - A missing file gives the fixed message, exit code 1 and nothing on the normal output.
  **Check**: `uv run pytest` passes.

**Checkpoint**: all three stories work.

---

## Phase 6: Polish

- [X] T014 [P] Update `README.md`: `JWT_SECRET` is no longer a required setting, `JWT_PUBLIC_KEY` is needed
  only in `prod`, and how to make a test token and call the chat route.
  **Check**: `git grep -n JWT_SECRET -- README.md` finds nothing.
- [X] T015 [P] Update `docs/nodes/02-gateway.md` (FR-017): GW-1 describes RS256 and the two sources of the
  public key, and the slices list has a 4b line.
  **Check**: GW-1 no longer mentions a shared secret.
- [X] T016 Prove the tests catch broken checks. In a scratch copy, one change at a time: allow `HS256` as
  well, allow `RS512` as well, skip the signature check, skip the RSA type check, skip the 2048 bit check, write the key file in
  `test` too, and put the key text in the warning.
  **Check**: each change makes at least one test fail. The project's own files are untouched.
- [X] T017 Run the whole suite, then walk through every step of
  `specs/017-rs256-tokens/quickstart.md` and record what was seen. Step 6 needs Docker; if Docker is not
  running, say so and do not count it as done.
  **Check**: `uv run pytest` passes and each step matches its expected result.
  **Seen on 2026-12-30**: all seven steps match. For step 6, the image builds, holds no `.local`, `.pem` or
  `.env` file although the real key file existed on the computer, starts in `test`, and refuses to start
  in `prod` without a key.
- [X] T018 Update `docs/roadmap.md` (row 4b to done) and rewrite `docs/status.md`, keeping it under one
  page: what 4b changed, the new test count, any quickstart step not done, and 4c as the next step with
  its open question.
  **Check**: both files agree, and `status.md` still lists the other open questions.

---

## Dependencies & Execution Order

- **Setup** (T001, T002), then **Foundational** (T003 to T005), then the stories.
- **US1**: T006, then T007, then T008. T008 must follow T006, because the old secret is used until then.
- **US2**: T009, then T010. It needs US1, because its tests read RS256 tokens.
- **US3**: T011, then T012, then T013. It needs US1. It follows US2 because both change `keys.py`.
- **Polish**: T014 and T015 at any time after US3, then T016, T017 and T018 in order.

### Parallel Opportunities

T002 can run beside T001. T014 and T015 can run together. The rest share files, so they run in order.

```text
Task: "Update README.md"
Task: "Update docs/nodes/02-gateway.md"
```

## Implementation Strategy

1. **MVP**: phases 1 to 3. RS256 works in `local` and `test`, and `prod` refuses to start.
2. Add US2, so `prod` can start with a real public key.
3. Add US3, so tokens can be made by hand.
4. Polish, then stop for review before any commit.
