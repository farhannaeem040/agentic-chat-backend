import json  # json = parses a captured log line back into a dict, e.g. json.loads('{"level": "INFO"}')
import logging  # logging = used to set caplog's capture level to INFO, matching the no-leak rule's scope
import pytest  # pytest = provides the caplog fixture used to capture log output
from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed
from app.main import app  # app = the real FastAPI app, imported here to trigger the real startup
from app.core.logging import JsonFormatter, setup_logging  # JsonFormatter/setup_logging = under test here

SAMPLE_TEXT = "refund the extra payment for invoice INV-1043"  # sample text standing in for a user message


def test_logs_never_contain_message_text(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)  # captures INFO and above, matching FR-007's scope
    client = TestClient(app)  # client = triggers the real app startup the first time it is used
    response = client.get("/healthz", headers={"X-Sample": SAMPLE_TEXT})  # SAMPLE_TEXT is in play during this call
    assert response.status_code == 200  # 200 = the expected HTTP status, unchanged from Feature 1a
    assert SAMPLE_TEXT not in caplog.text  # SAMPLE_TEXT must not appear anywhere in the captured log output


def test_log_line_is_valid_json_with_required_fields(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)  # captures INFO and above, the same scope as the app's own logger
    caplog.handler.setFormatter(JsonFormatter())  # format captured lines the same way the app really does
    setup_logging()  # idempotent (T001); writes one more "app startup" line for this test to capture
    lines = [line for line in caplog.text.splitlines() if line.strip()]  # lines = non-empty captured lines
    parsed = json.loads(lines[-1])  # parsed = e.g. {"time": "...", "level": "INFO", "request_id": "", ...}
    assert {"time", "level", "message", "request_id"} <= parsed.keys()  # all four required fields are present


def test_setup_logging_is_idempotent() -> None:
    setup_logging()  # first call; already called once at app import time, so this is at least a second call
    setup_logging()  # second call in a row
    handler_count = len(logging.getLogger("app").handlers)  # handler_count = e.g. 1, never 2 or more
    assert handler_count == 1  # exactly one handler, so one event still writes exactly one line (FR-012)
