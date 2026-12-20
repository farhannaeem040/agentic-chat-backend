import json  # json = parses a captured log line back into a dict, e.g. json.loads('{"request_id": "x"}')
import logging  # logging = used to set caplog's capture level to INFO
import pytest  # pytest = provides the caplog fixture used to capture log output
from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed
from app.main import app  # app = the real FastAPI app under test
from app.core.logging import JsonFormatter  # JsonFormatter = used to format captured log lines like the app does

client = TestClient(app)  # client = sends requests straight to app, e.g. client.get("/healthz")


def _last_request_id(caplog: pytest.LogCaptureFixture) -> str:
    # app_records = only this app's own log records, e.g. excludes httpx's own "HTTP Request: ..." records
    app_records = [record for record in caplog.records if record.name == "app"]
    line = caplog.handler.format(app_records[-1])  # line = the most recent "app" line, formatted as JSON
    return json.loads(line)["request_id"]  # the request_id field of that line, e.g. "my-own-id-123"


def test_request_id_rules(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)  # captures INFO and above, where every request's log line is written
    caplog.handler.setFormatter(JsonFormatter())  # format captured lines the same way the app really does

    # Part 1: a supplied id that matches FR-011's shape is echoed back and matches the log line.
    supplied_id = "my-own-id-123"  # supplied_id = 13 characters of letters, digits and dashes
    response = client.get("/healthz", headers={"X-Request-ID": supplied_id})  # send our own id
    assert response.headers["X-Request-ID"] == supplied_id  # the exact same id comes back
    assert _last_request_id(caplog) == supplied_id  # and it is the id in that request's log line

    # Part 2: an omitted id still gives a response header that matches that request's log line.
    response = client.get("/healthz")  # no X-Request-ID header sent this time
    generated_id = response.headers["X-Request-ID"]  # generated_id = e.g. "3fa85f64-5717-4562-b3fc-2c963f66afa6"
    assert generated_id != ""  # a real id was generated, not left empty
    assert _last_request_id(caplog) == generated_id  # and it matches the log line for this request

    # Part 3: a 100-character id fails FR-011's 64-character limit and is replaced.
    oversized_id = "a" * 100  # oversized_id = 100 repeated "a" characters, too long to be reused
    response = client.get("/healthz", headers={"X-Request-ID": oversized_id})  # send the oversized id
    assert response.headers["X-Request-ID"] != oversized_id  # the oversized id was not reused
    assert _last_request_id(caplog) == response.headers["X-Request-ID"]  # the new id still matches the log line
