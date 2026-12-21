import json  # json = parses a captured log line back into a dict, e.g. json.loads('{"level": "INFO"}')
import logging  # logging = used to set caplog's capture level to INFO, matching the no-leak rule's scope
import pytest  # pytest = provides the caplog fixture used to capture log output
from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed
from app.main import app  # app = the real FastAPI app, imported here to trigger the real startup
from app.core.logging import DailyFileHandler, JsonFormatter, log_message_for_debug, setup_logging  # under test here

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
    handlers = logging.getLogger("app").handlers  # handlers = e.g. [StreamHandler(...), DailyFileHandler(...)]
    stream_handlers = [h for h in handlers if isinstance(h, logging.StreamHandler)]  # the console handler(s)
    file_handlers = [h for h in handlers if isinstance(h, DailyFileHandler)]  # the daily file handler(s)
    assert len(stream_handlers) == 1  # exactly one console handler, never duplicated (FR-012)
    assert len(file_handlers) == 1  # exactly one file handler, never duplicated (FR-012)


def test_setup_logging_sets_debug_for_local_and_test_env() -> None:
    setup_logging(app_env="local")  # app_env="local" -> the "app" logger's level should become DEBUG
    assert logging.getLogger("app").level == logging.DEBUG  # DEBUG = local development gets the debug line
    setup_logging(app_env="test")  # app_env="test" -> the "app" logger's level should also become DEBUG
    assert logging.getLogger("app").level == logging.DEBUG  # DEBUG = automated test runs get it too
    setup_logging(app_env="prod")  # app_env="prod" -> the "app" logger's level should become INFO
    assert logging.getLogger("app").level == logging.INFO  # INFO = production never gets the debug line


def test_log_message_for_debug_writes_full_text_outside_prod(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="app")  # captures DEBUG and above, only from the "app" logger
    log_message_for_debug(SAMPLE_TEXT, app_env="local")  # app_env="local" -> this call must write a line
    assert caplog.text.count(SAMPLE_TEXT) == 1  # SAMPLE_TEXT appears exactly once in the captured output


def test_log_message_for_debug_never_writes_in_prod(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="app")  # DEBUG is active here too, to prove the gate is app_env
    log_message_for_debug(SAMPLE_TEXT, app_env="prod")  # app_env="prod" -> this call must write nothing
    assert SAMPLE_TEXT not in caplog.text  # SAMPLE_TEXT never appears, even though the level allowed DEBUG


def test_log_message_for_debug_never_writes_for_unknown_env(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="app")  # DEBUG is active, so only app_env can stop the line
    log_message_for_debug(SAMPLE_TEXT, app_env="production")  # "production" = a typo for "prod"; must write nothing
    assert SAMPLE_TEXT not in caplog.text  # only "local" and "test" may write the text; anything else is silent
