# Workflow: a client sends GET /readyz, with no input, to check the app can reach the database
# right now. The route calls the one function this folder exposes for that, database_is_up(), and
# turns its True/False answer into the right status code and body. It never touches the database
# itself and never sees a raw exception — database_is_up() already caught and logged that.
# Returns: 200 {"status": "ok"} when the database answered; 503 {"status": "database unavailable"}
#          when it did not (unreachable, timed out after 2s, or any other connection failure).
# Sample input: GET /readyz
# Sample output: {"status": "ok"}  (or, with the database down: {"status": "database unavailable"})
from fastapi import APIRouter  # APIRouter = a small group of routes that main.py can include
from fastapi.responses import JSONResponse  # JSONResponse = lets this route set a non-200 status code

from app.db.check import database_is_up  # database_is_up = the one call this route makes to app/db/

router = APIRouter()  # router = holds the one route below, e.g. "/readyz"


@router.get("/readyz", response_model=None)  # response_model=None — the return type mixes dict and JSONResponse
def get_ready() -> dict[str, str] | JSONResponse:
    if database_is_up():  # True = the database answered within its 2-second connect_timeout
        return {"status": "ok"}  # reply body, e.g. {"status": "ok"}; FastAPI's default status is 200
    return JSONResponse(  # False = the database did not answer
        content={"status": "database unavailable"},  # reply body, e.g. {"status": "database unavailable"}
        status_code=503,  # status_code = 503, so a caller can tell "not ready" from "ready"
    )
