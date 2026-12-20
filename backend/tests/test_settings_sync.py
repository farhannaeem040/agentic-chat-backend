# Workflow: compares two lists of setting names — every validation_alias Settings defines in code,
# and every key the human-maintained backend/.env.example lists — and fails, naming the difference,
# if they ever disagree. This is the guard CLAUDE.md's settings rule asks for: ".env.example can
# never silently fall behind" (FR-013). No database connection, no Docker.
# Returns: nothing; pytest reports pass/fail.
# Sample input: none.
# Sample output: settings_names == env_example_names == {"APP_ENV", "LOG_DIR", "POSTGRES_DB", ...}
from pathlib import Path  # Path = finds backend/.env.example relative to this test file

from app.core.config import Settings  # Settings = the class whose fields this test reads

ENV_EXAMPLE = Path(__file__).parent.parent / ".env.example"  # ENV_EXAMPLE = e.g. "D:/.../backend/.env.example"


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
        names.add(key)  # adds e.g. "POSTGRES_DB" to the running set
    return names  # e.g. {"APP_ENV", "LOG_DIR", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD", ...}


def test_every_setting_is_documented_in_env_example() -> None:
    settings_names = _settings_names()  # settings_names = every validation_alias Settings defines
    env_example_names = _env_example_names()  # env_example_names = every key .env.example lists

    missing_from_example = settings_names - env_example_names  # e.g. set() when nothing is missing
    missing_from_settings = env_example_names - settings_names  # e.g. set() when nothing is stale

    assert not missing_from_example, f"Settings defines these but .env.example is missing them: {sorted(missing_from_example)}"
    assert not missing_from_settings, f".env.example lists these but Settings no longer defines them: {sorted(missing_from_settings)}"
