# Workflow: a client sends GET /healthz, with no input, to check the app is running.
# Returns: a JSON body, always {"status": "ok"}, with HTTP status 200.
# Sample input: GET /healthz
# Sample output: {"status": "ok"}
from fastapi import APIRouter  # APIRouter = a small group of routes that main.py can include

router = APIRouter()  # router = holds the one route below, e.g. "/healthz"


@router.get("/healthz")  # registers GET /healthz on this router
def get_health() -> dict[str, str]:
    status = "ok"  # status = "ok", the only value this route ever returns
    return {"status": status}  # reply body, e.g. {"status": "ok"}
