# Workflow: compares two lists of setting names — every validation_alias Settings defines in code,
# and every key the human-maintained backend/.env.example lists — and fails, naming the difference,
# if they ever disagree. This is the guard CLAUDE.md's settings rule asks for: ".env.example can
# never silently fall behind" (FR-013). No database connection, no Docker.
# Names ending in _DB_URL are the CXI connections, one for each role (feature 4c). The app looks them up by
# the role's name, so they are not Settings fields. They are left out of that comparison and checked on
# their own below.
# Returns: nothing; pytest reports pass/fail.
# Sample input: none.
# Sample output: settings_names == env_example_names == {"APP_ENV", "LOG_DIR", "POSTGRES_DB", ...}
from pathlib import Path  # Path = finds backend/.env.example relative to this test file

from app.core.config import Settings  # Settings = the class whose fields this test reads

ENV_EXAMPLE = Path(__file__).parent.parent / ".env.example"  # ENV_EXAMPLE = e.g. "D:/.../backend/.env.example"

ROLE_SETTING_ENDING = "_DB_URL"  # ROLE_SETTING_ENDING = how every role's connection setting ends, e.g. "ADMIN_DB_URL"


def _settings_names() -> set[str]:
    # every field's validation_alias is the env var name Settings actually reads, e.g. "POSTGRES_DB"
    return {
        field.validation_alias for field in Settings.model_fields.values()
    }  # e.g. {"APP_ENV", "LOG_DIR", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_HOST", "POSTGRES_PORT"}


def _env_example_names() -> set[str]:
    # reads backend/.env.example and collects the key from every uncommented KEY=value line
    names = set()  # names = e.g. set() while building up, then {"APP_ENV", "LOG_DIR", ...}
    for raw_line in ENV_EXAMPLE.read_text().splitlines():  # raw_line = e.g. "POSTGRES_DB=agentic_chat"
        line = raw_line.strip()  # line = raw_line with leading/trailing whitespace removed
        if not line or line.startswith("#"):  # skips blank lines and comment lines, e.g. "# POSTGRES_HOST: ..."
            continue
        if "=" not in line:  # skips any stray non-assignment line, defensively
            continue
        key, _, _ = line.partition("=")  # key = e.g. "POSTGRES_DB", discarding the "=agentic_chat" part
        if key.endswith(ROLE_SETTING_ENDING):  # skips a role's connection, e.g. "ADMIN_DB_URL"
            continue
        names.add(key)  # adds e.g. "POSTGRES_DB" to the running set
    return names  # e.g. {"APP_ENV", "LOG_DIR", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD", ...}


def test_every_setting_is_documented_in_env_example() -> None:
    settings_names = _settings_names()  # settings_names = every validation_alias Settings defines
    env_example_names = _env_example_names()  # env_example_names = every key .env.example lists

    missing_from_example = settings_names - env_example_names  # e.g. set() when nothing is missing
    missing_from_settings = env_example_names - settings_names  # e.g. set() when nothing is stale

    assert not missing_from_example, f"Settings defines these but .env.example is missing them: {sorted(missing_from_example)}"
    assert not missing_from_settings, f".env.example lists these but Settings no longer defines them: {sorted(missing_from_settings)}"


def test_role_settings_are_documented() -> None:
    lines = ENV_EXAMPLE.read_text().splitlines()  # lines = e.g. ["APP_ENV=local", ..., "ADMIN_DB_URL="]
    assert "ADMIN_DB_URL=" in lines  # the whole line, so the example can never hold a real login or password
    assert "USER_DB_URL=" in lines


def test_every_role_setting_in_the_example_is_empty() -> None:
    for line in ENV_EXAMPLE.read_text().splitlines():  # line = e.g. "ADMIN_DB_URL="
        if line.startswith("#") or ROLE_SETTING_ENDING + "=" not in line:  # a comment or another setting
            continue
        assert line.endswith(ROLE_SETTING_ENDING + "=")  # nothing may follow the "=" sign


def test_no_settings_field_looks_like_a_role_setting() -> None:
    for name in _settings_names():  # name = e.g. "POSTGRES_DB"
        assert not name.endswith(ROLE_SETTING_ENDING)  # such a name could be reached with a role's name
