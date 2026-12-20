from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed
from app.main import app  # app = the FastAPI app under test

client = TestClient(app)  # client = sends requests straight to app, e.g. client.get("/healthz")


def test_healthz_returns_status_ok():
    response = client.get("/healthz")  # response = result of GET /healthz
    assert response.status_code == 200  # 200 = the expected HTTP status
    assert response.json() == {"status": "ok"}  # exact body required by the contract
