# Workflow: a client sends POST /api/v1/chat with a JSON body holding one field, "message" (for
# example the refund-dispute message below). FastAPI validates that body against ChatRequest before
# this route's own code runs at all: a missing or empty message, a message over 4000 characters, or
# any extra field (for example a caller-supplied "user_id") is rejected with 422, and this route is
# never called for those cases. For a valid body, this route calls exactly one function,
# run_chat(), from the services layer, and wraps its answer in a ChatResponse. The route itself
# holds no other logic — building the agent's starting state, running the graph, and producing the
# answer text all happen inside run_chat(), not here.
# Returns: 200 with {"reply": "<the agent's answer>"} for a valid body; FastAPI's own 422 response
#          for an invalid one (see ChatRequest's field rules below).
# Sample input: POST /api/v1/chat
#               {"message": "I was charged twice for invoice INV-1043, please refund the extra payment."}
# Sample output: {"reply": "Not built yet"}
from fastapi import APIRouter  # APIRouter = a small group of routes that main.py can include
from pydantic import BaseModel, ConfigDict, Field  # BaseModel/ConfigDict/Field = request/response validation

from app.services.chat_service import run_chat  # run_chat = the one function this route calls; never the agent directly

router = APIRouter()  # router = holds the one route below, e.g. "/api/v1/chat"


class ChatRequest(BaseModel):  # ChatRequest = the shape FastAPI requires the request body to match
    model_config = ConfigDict(extra="forbid")  # extra="forbid" -> any field besides "message" is rejected

    # message = e.g. "hello"; required; min_length=1 rejects "", max_length=4000 rejects anything longer
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):  # ChatResponse = the shape this route always returns on success
    reply: str  # reply = e.g. "Not built yet"; the agent's answer, unchanged from feature 1d1/1d2


@router.post("/api/v1/chat")  # registers POST /api/v1/chat on this router
def post_chat(request: ChatRequest) -> ChatResponse:
    reply = run_chat(request.message)  # reply = e.g. "Not built yet"; the only call this route makes
    return ChatResponse(reply=reply)  # response body, e.g. {"reply": "Not built yet"}
