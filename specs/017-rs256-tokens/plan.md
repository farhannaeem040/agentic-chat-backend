# Implementation Plan: Sign tokens with RS256

**Branch**: `017-rs256-tokens` (work stays on `main`) | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/017-rs256-tokens/spec.md`

## Summary

`read_token()` checks tokens with an RSA public key and accepts only RS256. A new file,
`app/gateway/keys.py`, prepares the key once at startup: a new pair in `local` and `test`, or
`JWT_PUBLIC_KEY` in `prod`, where a missing or unusable key stops the app. In `local` the private key is
also saved to an ignored file, which `scripts/make_token.py` uses to print a test token. `JWT_SECRET` is
removed. The claims, the 401 and the rate limit do not change.

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: FastAPI and PyJWT, as today. One new package, `cryptography`, added as
`pyjwt[crypto]` ([research.md](./research.md), Decision 1).

**Storage**: No database change. One throwaway key file in `local`.

**Testing**: `uv run pytest` from `backend/`, offline, with a key pair made in memory.

**Target Platform**: Windows for development, Linux container.

**Project Type**: Web service, backend only.

**Performance Goals**: None beyond today. Making a key pair took 0.04 seconds, once per start.

**Constraints**: No key or token in any log or error. The 401 stays identical for every bad token.

**Scale/Scope**: One new app file, one script, small edits elsewhere.

## Constitution Check

| # | Principle | Status | Notes |
|---|---|---|---|
| 1 | Spec First | PASS | Delivers GW-1 and GW-2. GW-3 and GW-5 are unchanged. |
| 2 | Model Proposes, Code Decides | PASS | The user id still comes only from the verified token. |
| 3 | Denied Stops, Writes Run Once | N/A | No steps or writes. |
| 4 | Tool Results Are Data | N/A | No tools. |
| 5 | State Lives In Our Tables | PASS | Keys are configuration, not conversation state. |
| 6 | Free, Repeatable Tests | PASS | Offline, no stored key. |
| 7 | Private By Default | PASS | Fixed error text, class name only in the warning, values hidden in settings errors. |
| 8 | Simple And Readable | PASS | Plain functions and one dataclass. |
| 9 | Small Steps | PASS | One roadmap row. |

Checked again after the design: no change, no violations.

## Project Structure

### Documentation (this feature)

```text
specs/017-rs256-tokens/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/token-signing.md
└── tasks.md        # made later by /speckit-tasks
```

### Source Code (repository root)

```text
.gitignore                      # add .local/
README.md                       # required settings, how to make a test token
backend/
├── pyproject.toml, uv.lock     # pyjwt[crypto]
├── .env.example                # JWT_SECRET out, JWT_PUBLIC_KEY in (empty)
├── .env                        # same change, by a script that prints no values
├── .dockerignore               # add .local
├── docker-compose.yml          # comment only: it names JWT_SECRET
├── app/
│   ├── main.py                 # call setup_keys(settings) after setup_logging()
│   ├── core/config.py          # JWT_SECRET out, JWT_PUBLIC_KEY in, hide values in errors
│   ├── core/logging.py         # log_key_file_not_saved(error_class)
│   ├── gateway/keys.py         # NEW: TokenKeys, setup_keys(), current_keys()
│   ├── gateway/token.py        # RS256 and the public key
│   └── api/auth.py, chat.py    # comments only
├── scripts/make_token.py       # NEW
└── tests/
    ├── conftest.py             # no JWT_SECRET; build_valid_token() signs with RS256
    ├── test_gateway_token.py, test_api_auth.py, test_chat_route.py   # RS256 tokens, new refusals
    ├── test_config.py          # a settings error shows no values
    ├── test_dockerignore.py    # .local is excluded
    ├── test_gateway_keys.py    # NEW: the three environments, bad keys, file cannot be written
    └── test_make_token.py      # NEW: the script's token is accepted; missing file message
docs/
├── nodes/02-gateway.md         # GW-1 and the 4b slice
├── roadmap.md                  # row 4b done
└── status.md
```

**Structure Decision**: The keys live in `gateway/`, which already owns token checks and may import
`core`. No layer rule changes. `scripts/` is a new folder outside `app/`, because the script is a
developer tool and not part of the server.

## Notes for the tasks

* Every bad token in the tests keeps exactly one fault. Tokens that test a claim must be correctly
  signed with RS256, or they would be refused for the wrong reason, as happened after feature 4a.
* Change the settings, `read_token()` and the test helpers together. The suite cannot pass between them.
* Tests must never write the real key file, because that would break a running local app's script.

## Complexity Tracking

No violations.
