from fastapi.testclient import TestClient

from aura_core.testing.fake_name_anonymizer import FakeNameAnonymizer
from aura_serving.main.config import Settings
from aura_serving.main.container import Container
from aura_serving.main.create_app import create_app


def build_client(*, is_loaded: bool) -> TestClient:
    container = Container(
        settings=Settings(),
        model_version="anonymizer-rules-v1",
        name_anonymizer=FakeNameAnonymizer() if is_loaded else None,
    )
    return TestClient(create_app(container), raise_server_exceptions=False)


def test_health_returns_ok_with_model_version_when_anonymizer_is_loaded() -> None:
    response = build_client(is_loaded=True).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_version": "anonymizer-rules-v1"}
    assert response.headers["x-correlation-id"]


def test_health_returns_503_error_response_when_anonymizer_is_not_loaded() -> None:
    response = build_client(is_loaded=False).get("/health", headers={"X-Correlation-Id": "req-1"})

    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "ANONYMIZER_UNAVAILABLE"
    assert body["error"]["correlation_id"] == "req-1"
    assert response.headers["x-correlation-id"] == "req-1"
