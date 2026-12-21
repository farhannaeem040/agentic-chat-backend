# Workflow: `docker build backend` (or `docker compose up --build`, run from backend/) builds this
# image in one stage: install uv, install locked dependencies first so that layer is cached, then copy
# in the app's own source and set the start command.
# Returns: an image that, when run, serves the FastAPI app with uvicorn on 0.0.0.0:8000 inside the container.
# Sample input: this Dockerfile plus backend/pyproject.toml, backend/uv.lock and backend/app/ on disk.
# Sample output: `docker run <image>` starts uvicorn and answers GET /healthz once the container is up.
#
# Note: ENV/ARG lines below use a comment on the line ABOVE, not a trailing "# ..." on the same line —
# Docker's parser treats anything after "ENV key=value" on the same line as another key=value pair, not
# a comment, and fails with a syntax error.

# FROM = the base image, e.g. a slim Debian with Python 3.12 and no extra OS packages
FROM python:3.12-slim

# copies the uv binary (version 0.13.4, matching this machine's `uv --version`) into /bin/uv
COPY --from=ghcr.io/astral-sh/uv:0.13.4 /uv /bin/uv

# every later instruction runs from /app inside the image, e.g. COPY . . lands at /app
WORKDIR /app

# PYTHONUNBUFFERED=1 = Python's stdout/stderr are not buffered, so `docker compose logs app` shows lines as they're printed
ENV PYTHONUNBUFFERED=1

# copies only the two files `uv sync` needs first, e.g. pyproject.toml and uv.lock, so this layer is cached and reused unless a dependency changes
COPY pyproject.toml uv.lock ./

# installs exactly what uv.lock pins (e.g. fastapi, sqlalchemy, alembic, psycopg[binary], pydantic-settings, uvicorn); --frozen never updates the lock file, --no-dev skips pytest/httpx
RUN uv sync --frozen --no-dev

# copies the rest of the app's source, e.g. app/, migrations/, alembic.ini, honoring .dockerignore so .env and the rest never get copied
COPY . .

# puts the virtualenv uv sync just created (e.g. /app/.venv/bin/uvicorn) ahead of the system Python on PATH
ENV PATH="/app/.venv/bin:$PATH"

# documents that the container listens on port 8000; informational only, publishing happens in docker-compose.yml
EXPOSE 8000

# the command the container runs by default, e.g. starts serving GET /healthz on 0.0.0.0:8000 inside the container
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
