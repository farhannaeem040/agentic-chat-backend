import logging  # logging = used to set caplog's capture level for the debug-log-gate tests below
import pytest  # pytest = provides the caplog and monkeypatch fixtures used in this file
from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed

from app import services  # services = the package this file checks T011b's "no agent import" rule against
from app.main import app  # app = the real FastAPI app, imported here to trigger the real startup
from app.services import chat_service  # chat_service = where run_chat and _compiled_graph live

client = TestClient(app)  # client = sends requests straight to app, e.g. client.post("/api/v1/chat", ...)

REFUND_MESSAGE = (  # REFUND_MESSAGE = the project's own standing example, from docs/examples/refund_dispute.md
    "I was charged twice for invoice INV-1043, please refund the extra payment."
)


def test_refund_message_returns_fixed_reply() -> None:
    response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE})  # the project's own example
    assert response.status_code == 200  # 200 = a valid request always succeeds (FR-005)
    assert response.json() == {"reply": "Not built yet"}  # the fixed placeholder answer (SC-001)


def test_chat_response_carries_request_id() -> None:
    response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE})  # same valid request
    assert response.headers["X-Request-ID"] != ""  # a real id is present on a successful call (FR-011, SC-003)


def test_empty_message_is_rejected() -> None:
    response = client.post("/api/v1/chat", json={"message": ""})  # "" fails min_length=1
    assert response.status_code == 422  # 422 = FastAPI's own validation-error status (FR-002)
    assert response.headers["X-Request-ID"] != ""  # the id is present on a rejected call too (FR-011, SC-003)


def test_missing_message_is_rejected() -> None:
    response = client.post("/api/v1/chat", json={})  # {} has no "message" field at all
    assert response.status_code == 422  # a missing required field is rejected the same way as empty


def test_overlong_message_is_rejected() -> None:
    overlong_message = "a" * 4001  # 4001 characters -> one character past max_length=4000
    response = client.post("/api/v1/chat", json={"message": overlong_message})
    assert response.status_code == 422  # 422 = FastAPI's own validation-error status (FR-003)


def test_message_at_length_limit_is_accepted() -> None:
    message_at_limit = "a" * 4000  # exactly 4000 characters -> the limit itself, not over it
    response = client.post("/api/v1/chat", json={"message": message_at_limit})
    assert response.status_code == 200  # exactly at the limit is accepted, only longer is rejected


def test_extra_field_is_rejected() -> None:
    body = {"message": "hi", "user_id": "someone-else"}  # user_id = a caller trying to pick their own identity
    response = client.post("/api/v1/chat", json=body)
    assert response.status_code == 422  # extra="forbid" rejects any field besides "message" (FR-004)
    assert "reply" not in response.text  # no reply was generated for this request


def test_graph_is_built_once() -> None:
    graph_before = chat_service._compiled_graph  # graph_before = the graph object before any call
    chat_service.run_chat("hi")  # run_chat called once; must not rebuild the graph
    chat_service.run_chat("hello")  # run_chat called a second time; still must not rebuild the graph
    graph_after = chat_service._compiled_graph  # graph_after = the graph object after both calls
    assert graph_before is graph_after  # the exact same object -> built once at import, not per call (FR-008)


def test_route_file_does_not_import_agent() -> None:
    import pathlib  # pathlib = reads app/api/chat.py's own source text, not its imported objects

    chat_py_path = pathlib.Path(services.__file__).parent.parent / "api" / "chat.py"  # chat.py's own path
    chat_py_text = chat_py_path.read_text(encoding="utf-8")  # chat_py_text = the file's full source text
    assert "app.agent" not in chat_py_text  # api/chat.py never names app.agent (FR-006, FR-007)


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
    client.post("/api/v1/chat", json={"message": DISTINCTIVE_TEXT})  # a real request through the real route
    assert caplog.text.count(DISTINCTIVE_TEXT) == 1  # the text appears exactly once (spec.md US3 Scenario 2)


def test_local_env_message_never_appears_at_info_and_above(
    caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", "local")  # same "local" environment as the test above
    caplog.set_level(logging.INFO)  # captures INFO and above only; no logger= -> matches test_logging.py
    client.post("/api/v1/chat", json={"message": DISTINCTIVE_TEXT})  # same distinctive message
    assert DISTINCTIVE_TEXT not in caplog.text  # never appears at INFO+, even outside production (FR-010)


def test_prod_env_message_never_appears_in_logs_even_at_debug_level(
    caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", "prod")  # APP_ENV="prod" -> run_chat reads this as app_env="prod"
    caplog.set_level(logging.DEBUG, logger="app")  # DEBUG is active, to prove the gate is the environment
    client.post("/api/v1/chat", json={"message": DISTINCTIVE_TEXT})  # same distinctive message, through prod
    assert DISTINCTIVE_TEXT not in caplog.text  # never appears, at any level, in production (SC-004)
