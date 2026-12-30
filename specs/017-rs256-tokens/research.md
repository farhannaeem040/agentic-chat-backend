# Research: Sign tokens with RS256

Each point marked "tested" was run on 2026-12-30 with PyJWT 2.15.1 and `cryptography` in a temporary
environment. Nothing was installed in the project.

## Decision 1: Add the `cryptography` package through PyJWT's extra

**Decision**: `uv add "pyjwt[crypto]"`. It replaces the plain `pyjwt` line in `pyproject.toml`.

**Rationale**: PyJWT cannot do RS256 without `cryptography`, which is not in `uv.lock` today. The extra
lets PyJWT choose a version it supports. The same package makes the key pair and reads the public key.

**Alternatives considered**: Another token library (replaces code that works). The `openssl` program
(not on every Windows machine).

## Decision 2: `algorithms=["RS256"]` is the only change to how a token is checked

**Decision**: In `read_token()`, change the key and the algorithm list. Everything else stays.

**Rationale**: Tested. HS256, unsigned, RS512, and the public key's text used as a shared secret all
raise `InvalidAlgorithmError`, a kind of `InvalidTokenError`, which `read_token()` already turns into
`TokenRejected`. So FR-002 and FR-004 need no new branch.

**Note for tests**: PyJWT refuses to *make* an HS256 token from a public key. The test for that attack
must build the signature by hand with the standard library (`hmac`).

## Decision 3: Check the public key ourselves at startup

**Decision**: In `prod`, read `JWT_PUBLIC_KEY` with `load_pem_public_key`, then require an RSA key of
at least 2048 bits. Any failure raises one fixed error naming the setting, using `from None`.

**Rationale**: Tested. That function refuses empty text, other text and a private key, but accepts an
elliptic curve key, so the RSA check is needed. If a private key were handed straight to PyJWT, each
request would fail with an `AttributeError`, which is a 500 and not a 401. 2048 bits is the minimum
RS256 allows.

**Alternatives considered**: A validator on `Settings`. Its error text shows the input value, which
breaks FR-015.

## Decision 4: Set up the keys with one call in `main.py`

**Decision**: `setup_keys(settings)` in a new file, `app/gateway/keys.py`, called in `main.py` right
after `setup_logging()`. It stores the keys in the module. `read_token()` gets them with
`current_keys()`.

**Rationale**: It matches `setup_logging()` and is easy to see. Logging must be ready first, for the
FR-010 warning. An error there stops the app before it serves anything (FR-006).

**Alternatives considered**: Making the keys when the module is imported, like the rate limiter. Then
any program that imports app code would replace the key file and break the running app's tokens.

## Decision 5: The key file is `backend/.local/jwt_private_key.pem`

**Decision**: One fixed path, worked out from the file's own location and not from the current folder.
`.local/` is added to `.gitignore` and `backend/.dockerignore`. It is not a setting.

**Rationale**: The app and the script always agree on the path. `uvicorn --reload` watches only `.py`
files, so writing the key does not cause a restart loop.

**Alternatives considered**: The `logs/` folder (it is shared with the Docker container, and a key is
not a log). A new setting (nobody needs to change it).

## Decision 6: The script does not import the app

**Decision**: `backend/scripts/make_token.py`, run with `uv run python scripts/make_token.py`. It reads
the key file, signs a token that lasts 60 minutes, and prints only the token. The path is written in
both the script and `keys.py`, and a test checks they are equal.

**Rationale**: The spec asks for a script outside the app. It then needs no `.env`.
The language option accepts any text, so a developer can also try a refused token such as `fr`.

**Alternatives considered**: A route that hands out tokens (dangerous if it ever reached production).

## Decision 7: `JWT_PUBLIC_KEY` is one line, with `\n` between the key's lines

**Decision**: An optional text setting, empty by default. The app turns a written `\n` into a real line
break, so both forms work.

**Rationale**: Tested. In `.env`, a value in double quotes gets real line breaks, but an unquoted one
or a server's own setting keeps the two characters `\` and `n`. One `replace` handles both. The default
must be empty because `local` and `test` do not need it (FR-008).

## Decision 8: Hide values in every settings error

**Decision**: Add `hide_input_in_errors=True` to the `Settings` configuration.

**Rationale**: Tested. Today, when a required setting is missing, the startup error prints part of the
other values. In the test it showed the `JWT_SECRET` value. The same would happen to `JWT_PUBLIC_KEY`
(FR-015), and it can already happen to `POSTGRES_PASSWORD`. The error still names the missing setting.

## Decision 9: Tests use the pair the app makes

**Decision**: `conftest.py` sets the fake environment and then imports `app.main`, which makes the
in-memory `test` pair. `build_valid_token()` signs with `current_keys().private_key`. Tests that need a
file pass a temporary path. A `prod` start is tested in a separate process.

**Rationale**: No key is stored in the repo or prepared by hand (FR-016). Making a pair took 0.04
seconds. Tests that call `setup_keys()` must put the shared pair back, with `monkeypatch`.
