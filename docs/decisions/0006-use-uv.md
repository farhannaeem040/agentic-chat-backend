# 0006: uv manages the packages

**Decision:** The project uses uv for dependencies and for running commands. Dependencies are listed in `backend/pyproject.toml` and locked in `backend/uv.lock`.

**Why:** One tool creates the virtual environment, installs packages and runs commands. It is fast and the same on every machine.

**What it means:** Use `uv add` to add a package and `uv run` to run a command. Do not use pip directly and do not make a requirements.txt. The Dockerfile also installs with uv.
