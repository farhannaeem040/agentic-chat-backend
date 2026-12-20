from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed

import app.api.ready as ready_module  # ready_module = lets tests monkeypatch its database_is_up name
from app.main import app  # app = the FastAPI app under test

client = TestClient(app)  # client = sends requests straight to app, e.g. client.get("/readyz")

# FAKE_PASSWORD = the value conftest.py sets for POSTGRES_PASSWORD; it must never appear in a
# response body or a log line, no matter how the database connection fails
FAKE_PASSWORD = "test-password-not-real"


def test_readyz_returns_503_with_closed_port():
    response = client.get("/readyz")  # response = result of GET /readyz; POSTGRES_PORT=59999 is closed
    assert response.status_code == 503  # 503 = the expected HTTP status when the database is unreachable
    assert response.json() == {"status": "database unavailable"}  # exact body required by the contract


def test_readyz_returns_ok_when_database_is_up(monkeypatch):
    monkeypatch.setattr(
        ready_module,  # ready_module = app.api.ready, where database_is_up was imported into
        "database_is_up",  # the name this route actually calls
        lambda: True,  # stand-in that always reports the database reachable, with no real connection
    )
    response = client.get("/readyz")  # response = result of GET /readyz, with the stand-in forcing True
    assert response.status_code == 200  # 200 = the expected HTTP status when the database answers
    assert response.json() == {"status": "ok"}  # exact body required by the contract


def test_readyz_failure_body_never_contains_fake_password():
    response = client.get("/readyz")  # response = result of GET /readyz; still fails, closed port
    assert FAKE_PASSWORD not in response.text  # the raw response body must never contain the password


def test_readyz_failure_log_never_contains_fake_password(caplog):
    with caplog.at_level("WARNING", logger="app"):  # captures every line the "app" logger writes at WARNING+
        client.get("/readyz")  # triggers one failed connection attempt and its log_database_not_ready call
    assert FAKE_PASSWORD not in caplog.text  # the captured log output must never contain the password
