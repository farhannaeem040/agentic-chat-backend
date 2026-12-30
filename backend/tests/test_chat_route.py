import datetime  # datetime = builds the wrong-key token's own exp claim, in test_wrong_signature_token_gives_401
import logging  # logging = used to set caplog's capture level for the debug-log-gate tests below

import jwt  # jwt = PyJWT; signs the one wrong-key token this file builds by hand
import pytest  # pytest = provides the caplog and monkeypatch fixtures used in this file
from cryptography.hazmat.primitives.asymmetric import rsa  # rsa = makes the wrong key for one test below
from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed

from app import services  # services = the package this file checks T011b's "no agent import" rule against
from app.api import chat as chat_module  # chat_module = app.api.chat, patched below to capture run_chat's call
from app.main import app  # app = the real FastAPI app, imported here to trigger the real startup
from app.services import chat_service  # chat_service = where run_chat and _compiled_graph live
from tests.conftest import build_valid_token, private_key_text  # build_valid_token = signs a test token; private_key_text = proves no leak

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

    def fake_run_chat(message: str, user_id: str, user_name: str = "", role: str = "", language: str = "en") -> str:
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

    def fake_run_chat(message: str, user_id: str, user_name: str = "", role: str = "", language: str = "en") -> str:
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


def test_extra_identity_fields_in_body_are_rejected() -> None:
    body = {  # three fields ChatRequest does not define at all
        "message": "hi",
        "user_name": "Someone Else",
        "role": "admin",
        "language": "ar",
    }
    response = client.post("/api/v1/chat", json=body, headers=AUTH_HEADER)
    assert response.status_code == 422  # extra="forbid" rejects every one of these (spec FR-002/Edge Cases)


def test_state_built_for_request_holds_tokens_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}  # captured = filled in by spy_agent_state below, e.g. {"user_id": "cus_8812", ...}

    def spy_agent_state(**kwargs):
        captured.update(kwargs)  # records every keyword AgentState was actually constructed with
        from app.agent.state import AgentState as RealAgentState  # imported here to avoid a module-level cycle

        return RealAgentState(**kwargs)  # the real graph still runs, unaffected by this spy

    monkeypatch.setattr(chat_service, "AgentState", spy_agent_state)  # patches AgentState as chat_service sees it
    token = build_valid_token(sub="cus_8812", role="customer", name="Sara Khan", language="ar")
    response = client.post(
        "/api/v1/chat",
        json={"message": REFUND_MESSAGE},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200  # the real graph still ran successfully
    assert captured["user_name"] == "Sara Khan"  # the token's own name reached AgentState
    assert captured["role"] == "customer"  # the token's own role reached AgentState
    assert captured["language"] == "ar"  # the token's own language reached AgentState


# NAME_MARKER is deliberately not DISTINCTIVE_TEXT below, nor any other file's own marker text — all
# tests in one pytest run share one day's log file, so reusing a marker would make an unrelated
# test see this text too.
NAME_MARKER = "distinctive-name-marker-9c1f-feature-4a"


def test_name_never_appears_in_logs_at_info_or_above(caplog: pytest.LogCaptureFixture) -> None:
    token = build_valid_token(sub="cus_8812", role="customer", name=NAME_MARKER)
    caplog.set_level(logging.DEBUG)  # captures every level, so a leak at any level would be caught
    response = client.post(
        "/api/v1/chat",
        json={"message": REFUND_MESSAGE},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert NAME_MARKER not in caplog.text  # the name never reaches any log line (spec FR-009)
    assert NAME_MARKER not in response.text  # ...nor the response body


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
    claims = {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": exp}  # claims = a valid-looking shape
    other_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)  # a key the app does not know
    token = jwt.encode(claims, other_private_key, algorithm="RS256")  # signed with the wrong private key
    response = client.post(
        "/api/v1/chat",
        json={"message": REFUND_MESSAGE},
        headers={"Authorization": f"Bearer {token}"},
    )
    _assert_401(response)


def test_hs256_token_gives_401() -> None:
    exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)  # exp = 5 minutes from now
    claims = {"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": exp}  # claims = complete and valid
    token = jwt.encode(claims, "a-shared-secret-of-at-least-32-characters", algorithm="HS256")  # signed the old way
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


def test_default_limit_of_requests_all_succeed() -> None:
    for _ in range(20):  # 20 = the real, unfaked shared limiter's default RATE_LIMIT_PER_MINUTE
        response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)
        assert response.status_code == 200  # every one of the 20 succeeds (feature 2c, spec FR-001)


def test_21st_request_is_refused_with_429_and_retry_after() -> None:
    for _ in range(20):  # 20 = cus_8812's default limit; all of these succeed first
        response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)
        assert response.status_code == 200

    response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)  # the 21st
    assert response.status_code == 429  # 429 = the one rate-limit refusal status (spec FR-002)
    assert response.json() == {"detail": "Too many requests"}  # the one fixed body, never the real reason
    retry_after = response.headers["Retry-After"]  # retry_after = e.g. "60"; always present on a refusal
    assert int(retry_after) >= 1  # a whole number of seconds, never less than one (spec FR-002)
    assert response.headers["X-Request-ID"] != ""  # a real id is present on a 429 too (spec FR-005)


def test_different_user_not_affected_by_rate_limit() -> None:
    for _ in range(20):  # exhausts cus_8812's own limit
        client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)

    other_token = build_valid_token(sub="cus_9999")  # other_token = a different caller entirely
    response = client.post(
        "/api/v1/chat",
        json={"message": REFUND_MESSAGE},
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 200  # cus_9999's own request succeeds, unaffected (spec FR-006)


def test_401_does_not_count_toward_limit() -> None:
    for _ in range(25):  # 25 = more than RATE_LIMIT_PER_MINUTE; none of these ever reach the limiter
        response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE})  # no Authorization header at all
        assert response.status_code == 401

    response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)  # now, a valid token
    assert response.status_code == 200  # still succeeds; the 25 earlier 401s never counted (spec FR-007)


def test_422_counts_toward_limit() -> None:
    for _ in range(20):  # 20 = cus_8812's default limit, each request with a body that fails validation
        response = client.post("/api/v1/chat", json={"message": ""}, headers=AUTH_HEADER)  # "" fails min_length=1
        assert response.status_code == 422

    response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)  # a 21st, valid body
    assert response.status_code == 429  # refused, not 200 -> the 20 preceding 422s each still counted (spec FR-008)


def test_429_body_and_headers_never_contain_sensitive_values(caplog: pytest.LogCaptureFixture) -> None:
    token = AUTH_HEADER["Authorization"].removeprefix("Bearer ")  # token = the literal token text sent on every call
    caplog.set_level(logging.DEBUG)  # captures every level, so a leak at any level would be caught

    for _ in range(20):  # exhausts cus_8812's own limit
        client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)

    response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)  # the 21st, refused
    assert response.status_code == 429
    assert token not in response.text  # the caller's own token never appears in the response (spec FR-004)
    assert token not in caplog.text  # ...nor anywhere in the logs (spec SC-005)
    assert private_key_text() not in response.text  # the private key never appears
    assert private_key_text() not in caplog.text
    assert "cus_8812" not in response.text  # the caller's own user id never appears either (spec FR-004)
    assert "cus_8812" not in caplog.text


def test_user_allowed_again_after_window_passes_through_route(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.gateway.rate_limit import limiter  # limiter = the one shared instance the route actually uses

    class FakeClock:
        def __init__(self) -> None:
            self.now = 0.0  # now = the current fake time, advanced directly by this test

        def __call__(self) -> float:
            return self.now  # called by limiter.check() exactly like time.monotonic()

    fake_clock = FakeClock()
    monkeypatch.setattr(limiter, "_clock", fake_clock)  # reverted automatically by pytest at test end

    for _ in range(20):  # exhausts cus_8812's own limit, all at fake_clock.now == 0.0
        response = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)
        assert response.status_code == 200

    refused = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)  # the 21st
    assert refused.status_code == 429

    fake_clock.now = 61.0  # simulate 61 seconds passing, no real waiting
    resumed = client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers=AUTH_HEADER)
    assert resumed.status_code == 200  # allowed again, once the window has passed (spec SC-004)
