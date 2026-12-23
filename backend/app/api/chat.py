# Workflow: a client sends POST /api/v1/chat with a request carrying a verified bearer token
# (Authorization: Bearer <token>) and a JSON body holding one field, "message" (for example the
# refund-dispute message below). The token is checked first, by the get_current_caller dependency:
# a missing header, a non-Bearer scheme, an empty token, or a token that fails verification is
# refused with 401 before the body is ever parsed (feature 2b). Only once the token passes does
# FastAPI validate the body against ChatRequest: a missing or empty message, a message over 4000
# characters, or any extra field (for example a caller-supplied "user_id") is rejected with 422,
# and this route is never called for those cases. For a valid token and body, this route calls
# exactly one function, run_chat(), from the services layer, passing the verified caller's own
# user id, and wraps the answer in a ChatResponse. The route itself holds no other logic —
# building the agent's starting state, running the graph, and producing the answer text all happen
# inside run_chat(), not here.
# Returns: 200 with {"reply": "<the agent's answer>"} for a valid token and body; 401 with
#          {"detail": "Unauthorized"} for a missing/invalid token; FastAPI's own 422 response for
#          an invalid body (see ChatRequest's field rules below).
# Sample input: POST /api/v1/chat
#               Authorization: Bearer <a token signed with the project's JWT_SECRET>
#               {"message": "I was charged twice for invoice INV-1043, please refund the extra payment."}
# Sample output: {"reply": "Not built yet"}
from fastapi import APIRouter, Depends  # APIRouter = a small group of routes; Depends = wires in the auth check
from pydantic import BaseModel, ConfigDict, Field  # BaseModel/ConfigDict/Field = request/response validation

from app.api.auth import get_current_caller  # get_current_caller = the one auth dependency (feature 2b)
from app.gateway.token import TokenResult  # TokenResult = the shape get_current_caller returns (user_id, role)
from app.services.chat_service import run_chat  # run_chat = the one function this route calls; never the agent directly

router = APIRouter()  # router = holds the one route below, e.g. "/api/v1/chat"


class ChatRequest(BaseModel):  # ChatRequest = the shape FastAPI requires the request body to match
    model_config = ConfigDict(extra="forbid")  # extra="forbid" -> any field besides "message" is rejected

    # message = e.g. "hello"; required; min_length=1 rejects "", max_length=4000 rejects anything longer
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):  # ChatResponse = the shape this route always returns on success
    reply: str  # reply = e.g. "Not built yet"; the agent's answer, unchanged from feature 1d1/1d2


@router.post("/api/v1/chat")  # registers POST /api/v1/chat on this router
def post_chat(
    request: ChatRequest,
    caller: TokenResult = Depends(get_current_caller),  # caller = e.g. TokenResult(user_id="cus_8812", role="customer")
) -> ChatResponse:
    reply = run_chat(request.message, user_id=caller.user_id)  # user_id = caller.user_id, e.g. "cus_8812"; never the body
    return ChatResponse(reply=reply)  # response body, e.g. {"reply": "Not built yet"}
