import logging  # logging = used to set caplog's capture level to INFO, matching the no-leak rule's scope
import pytest  # pytest = provides the caplog fixture used to capture log output
from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed
from app.main import app  # app = the real FastAPI app, imported here to trigger the real startup

SAMPLE_TEXT = "refund the extra payment for invoice INV-1043"  # sample text standing in for a user message


def test_logs_never_contain_message_text(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)  # captures INFO and above, matching FR-007's scope
    client = TestClient(app)  # client = triggers the real app startup the first time it is used
    response = client.get("/healthz", headers={"X-Sample": SAMPLE_TEXT})  # SAMPLE_TEXT is in play during this call
    assert response.status_code == 200  # 200 = the expected HTTP status, unchanged from Feature 1a
    assert SAMPLE_TEXT not in caplog.text  # SAMPLE_TEXT must not appear anywhere in the captured log output
