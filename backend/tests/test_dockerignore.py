# Workflow: reads backend/.dockerignore as plain text and checks it keeps the real secret file out of
# the image's build context (FR-011) — no Docker, no database, fully offline.
# Returns: nothing; pytest reports pass/fail.
# Sample input: backend/.dockerignore on disk.
# Sample output: both assertions pass when the file exists and lists ".env" as one of its lines.
from pathlib import Path  # Path = used to locate backend/.dockerignore relative to this test file

DOCKERIGNORE_PATH = Path(__file__).resolve().parent.parent / ".dockerignore"  # DOCKERIGNORE_PATH = e.g. "D:/agentic-chat-backend/backend/.dockerignore"


def test_dockerignore_file_exists():
    # Fails loudly if the file was ever deleted or renamed, since that alone would re-expose secrets.
    assert DOCKERIGNORE_PATH.is_file()  # is_file() = True only if backend/.dockerignore exists on disk


def test_dockerignore_excludes_dotenv():
    lines = DOCKERIGNORE_PATH.read_text(encoding="utf-8").splitlines()  # lines = e.g. [".env", ".env.*", ".venv", ...]
    stripped = [line.strip() for line in lines]  # stripped = each line with leading/trailing whitespace removed, e.g. ".env"
    assert ".env" in stripped  # ".env" must be exactly one of the lines, so the real secret file is always excluded


def test_dockerignore_excludes_local_keys():
    lines = DOCKERIGNORE_PATH.read_text(encoding="utf-8").splitlines()  # lines = e.g. [".env", ".env.*", ".local", ...]
    assert ".local" in lines  # ".local" must be exactly one of the lines, so the local private key is never in the image
