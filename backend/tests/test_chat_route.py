import datetime  # datetime = builds the wrong-secret token's own exp claim, in test_wrong_signature_token_gives_401
import logging  # logging = used to set caplog's capture level for the debug-log-gate tests below

import jwt  # jwt = PyJWT; signs the one wrong-secret token this file builds by hand
import pytest  # pytest = provides the caplog and monkeypatch fixtures used in this file
from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed

from app import services  # services = the package this file checks T011b's "no agent import" rule against
from app.api import chat as chat_module  # chat_module = app.api.chat, patched below to capture run_chat's call
from app.main import app  # app = the real FastAPI app, imported here to trigger the real startup
from app.services import chat_service  # chat_service = where run_chat and _compiled_graph live
from tests.conftest import build_valid_token  # build_valid_token = signs a test token with the fake JWT_SECRET

client = TestClient(app)  # client = sends requests straight to app, e.g. client.post("/api/v1/chat", ...)

REFUND_MESSAGE = (  # REFUND_MESSAGE = the project's own standing example, from docs/examples/refund_dispute.md
    "I was charged twice for invoice INV-1043, please refund the extra payment."
)

# AUTH_HEADER = a valid bearer token for the project's own example customer, built once for every
# test in this file that needs to reach past the new auth check (feature 2b)
AUTH_HEADER = {"Authorization": f"Bearer {build_valid_token()}"}


def test_refund_message_returns_fixed_reply() -> None:
    response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)  # the project's own example
    assert response.status_code == 200  # 200 = a valid request always succeeds (FR-005)
    assert response.json() == {"reply": "Not built yet"}  # the fixed placeholder answer (SC-001)


def test_chat_response_carries_request_id() -> None:
    response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)  # same valid request
    assert response.headers["X-Request-ID"] != ""  # a real id is present on a successful call (FR-011, SC-003)


def test_empty_message_is_rejected() -> None:
    response = client.post("/api/v1/chat", json={"message": ""}, headers=AUTH_HEADER)  # "" fails min_length=1
    assert response.status_code == 422  # 422 = FastAPI's own validation-error status (FR-002)
    assert response.headers["X-Request-ID"] != ""  # the id is present on a rejected call too (FR-011, SC-003)


def test_missing_message_is_rejected() -> None:
    response = client.post("/api/v1/chat", json={}, headers=AUTH_HEADER)  # {} has no "message" field at all
    assert response.status_code == 422  # a missing required field is rejected the same way as empty


def test_overlong_message_is_rejected() -> None:
    overlong_message = "a" * 4001  # 4001 characters -> one character past max_length=4000
    response = client.post("/api/v1/chat", json={"message": overlong_message}, headers=AUTH_HEADER)
    assert response.status_code == 422  # 422 = FastAPI's own validation-error status (FR-003)


def test_message_at_length_limit_is_accepted() -> None:
    message_at_limit = "a" * 4000  # exactly 4000 characters -> the limit itself, not over it
    response = client.post("/api/v1/chat", json={"message": message_at_limit}, headers=AUTH_HEADER)
    assert response.status_code == 200  # exactly at the limit is accepted, only longer is rejected


def test_extra_field_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    was_called = []  # was_called = filled in by fake_run_chat below, if it is ever called at all

    def fake_run_chat(message: str, user_id: str) -> str:
        was_called.append(True)  # proves run_chat was reached, which this test asserts never happens
        return "Not built yet"

    monkeypatch.setattr(chat_module, "run_chat", fake_run_chat)  # patches run_chat as app.api.chat sees it
    body = {"message": "hi", "user_id": "someone-else"}  # user_id = a caller trying to pick their own identity
    response = client.post("/api/v1/chat", json=body, headers=AUTH_HEADER)  # a valid token changes nothing (feature 2b, FR-007)
    assert response.status_code == 422  # extra="forbid" rejects any field besides "message" (FR-004)
    assert "reply" not in response.text  # no reply was generated for this request
    assert was_called == []  # run_chat was never called — the body's attempted user_id reaches nowhere (feature 2b, US3)


def test_graph_is_built_once() -> None:
    graph_before = chat_service._compiled_graph  # graph_before = the graph object before any call
    chat_service.run_chat("hi", user_id="cus_8812")  # run_chat called once; must not rebuild the graph
    chat_service.run_chat("hello", user_id="cus_8812")  # run_chat called a second time; still must not rebuild the graph
    graph_after = chat_service._compiled_graph  # graph_after = the graph object after both calls
    assert graph_before is graph_after  # the exact same object -> built once at import, not per call (FR-008)


def test_route_file_does_not_import_agent() -> None:
    import pathlib  # pathlib = reads app/api/chat.py's own source text, not its imported objects

    chat_py_path = pathlib.Path(services.__file__).parent.parent / "api" / "chat.py"  # chat.py's own path
    chat_py_text = chat_py_path.read_text(encoding="utf-8")  # chat_py_text = the file's full source text
    assert "app.agent" not in chat_py_text  # api/chat.py never names app.agent (FR-006, FR-007)


def test_user_id_reaching_run_chat_is_the_tokens_sub(monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = {}  # recorded = filled in by fake_run_chat below, e.g. {"user_id": "cus_8812"}

    def fake_run_chat(message: str, user_id: str) -> str:
        # message/user_id = whatever the route actually passed, e.g. "...", "cus_8812"
        recorded["user_id"] = user_id  # captures the one value this test needs to check
        return "Not built yet"  # same fixed placeholder reply the real run_chat returns today

    monkeypatch.setattr(chat_module, "run_chat", fake_run_chat)  # patches run_chat as app.api.chat sees it
    token = build_valid_token(sub="cus_8812")  # token = signed for a distinctive, known sub
    response = client.post(
        "/api/v1/chat",
        json={"message": REFUND_MESSAGE},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200  # the call still succeeds, the fake stands in for run_chat
    assert response.json() == {"reply": "Not built yet"}  # the route's own response is unchanged
    assert recorded["user_id"] == "cus_8812"  # the verified token's own sub, never a placeholder, never the body


# DISTINCTIVE_TEXT is deliberately not the project's shared "refund the extra payment..." sample
# text (used elsewhere, e.g. tests/test_log_file.py's SAMPLE_TEXT) — these tests below intentionally
# cause this exact text to be written to the real, shared daily log file (per spec, outside
# production), and reusing the other files' own sample text would make an unrelated test there
# see this text too, since every test in one pytest run shares one day's log file.
DISTINCTIVE_TEXT = "debug-gate-marker-fb2c6b1a-feature-1d3"  # a marker string unique to this file


def test_local_env_logs_message_once_at_debug_level(
    caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", "local")  # APP_ENV="local" -> run_chat reads this as app_env="local"
    caplog.set_level(logging.DEBUG, logger="app")  # captures DEBUG and above, from the "app" logger only
    client.post("/api/v1/chat", json={"message": DISTINCTIVE_TEXT}, headers=AUTH_HEADER)  # a real request through the real route
    assert caplog.text.count(DISTINCTIVE_TEXT) == 1  # the text appears exactly once (spec.md US3 Scenario 2)


def test_local_env_message_never_appears_at_info_and_above(
    caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", "local")  # same "local" environment as the test above
    caplog.set_level(logging.INFO)  # captures INFO and above only; no logger= -> matches test_logging.py
    client.post("/api/v1/chat", json={"message": DISTINCTIVE_TEXT}, headers=AUTH_HEADER)  # same distinctive message
    assert DISTINCTIVE_TEXT not in caplog.text  # never appears at INFO+, even outside production (FR-010)


def test_prod_env_message_never_appears_in_logs_even_at_debug_level(
    caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", "prod")  # APP_ENV="prod" -> run_chat reads this as app_env="prod"
    caplog.set_level(logging.DEBUG, logger="app")  # DEBUG is active, to prove the gate is the environment
    client.post("/api/v1/chat", json={"message": DISTINCTIVE_TEXT}, headers=AUTH_HEADER)  # same distinctive message, through prod
    assert DISTINCTIVE_TEXT not in caplog.text  # never appears, at any level, in production (SC-004)


def _assert_401(response) -> None:
    # response = whatever client.post(...) returned
    assert response.status_code == 401  # the one status every refusal uses
    assert response.json() == {"detail": "Unauthorized"}  # the one fixed body, never the real reason
    assert response.headers["WWW-Authenticate"] == "Bearer"  # the one fixed header
    assert response.headers["X-Request-ID"] != ""  # a real id is present on a 401 too


def test_no_header_gives_401() -> None:
    response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE})  # no headers= argument at all
    _assert_401(response)


def test_basic_scheme_gives_401() -> None:
    response = client.post(
        "/api/v1/chat",
        json={"message": REFUND_MESSAGE},
        headers={"Authorization": "Basic dXNlcjpwYXNz"},  # a different, valid-looking scheme
    )
    _assert_401(response)


def test_empty_bearer_gives_401() -> None:
    for authorization in ["Bearer", "Bearer ", "Bearer   "]:  # no space, one space, spaces only
        response = client.post(
            "/api/v1/chat",
            json={"message": REFUND_MESSAGE},
            headers={"Authorization": authorization},
        )
        _assert_401(response)


def test_expired_token_gives_401() -> None:
    token = build_valid_token(expired=True)  # token = correctly signed, but its exp is 5 minutes in the past
    response = client.post(
        "/api/v1/chat",
        json={"message": REFUND_MESSAGE},
        headers={"Authorization": f"Bearer {token}"},
    )
    _assert_401(response)


def test_wrong_signature_token_gives_401() -> None:
    exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)  # exp = 5 minutes from now
    claims = {"sub": "cus_8812", "role": "customer", "exp": exp}  # claims = a valid-looking shape
    token = jwt.encode(claims, "a-completely-different-secret-value", algorithm="HS256")  # signed with the wrong secret
    response = client.post(
        "/api/v1/chat",
        json={"message": REFUND_MESSAGE},
        headers={"Authorization": f"Bearer {token}"},
    )
    _assert_401(response)


def test_malformed_token_gives_401(caplog: pytest.LogCaptureFixture) -> None:
    marker = "distinctive-bad-token-marker-7f3a"  # marker = a string unique to this test, never used elsewhere
    caplog.set_level(logging.DEBUG)  # captures every level, so a leak at any level would be caught
    response = client.post(
        "/api/v1/chat",
        json={"message": REFUND_MESSAGE},
        headers={"Authorization": f"Bearer {marker}"},
    )
    _assert_401(response)
    assert marker not in response.text  # the bogus token text never appears in the response (FR-004)
    assert marker not in caplog.text  # ...and never appears anywhere in the logs either (SC-003)


def test_empty_body_with_no_token_gives_401_not_422() -> None:
    response = client.post("/api/v1/chat", json={})  # no token, and a body that would otherwise fail validation
    _assert_401(response)  # refused for its missing token, never for its missing message (FR-003)
