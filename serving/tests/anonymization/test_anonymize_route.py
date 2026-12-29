from fastapi.testclient import TestClient

from aura_serving.main.config import Settings
from aura_serving.main.container import Container, build_container
from aura_serving.main.create_app import create_app


def build_real_client() -> TestClient:
    container = build_container(Settings())
    return TestClient(create_app(container), raise_server_exceptions=False)


def test_returns_200_preserving_order_and_record_ids_with_real_anonymizer() -> None:
    client = build_real_client()
    body = {
        "items": [
            {"record_id": "b", "text": "meu nome é Camila e amei"},
            {"record_id": "a", "text": "Chegou rápido"},
            {"record_id": "c", "text": "A Mariana disse que dura"},
        ]
    }

    response = client.post("/v1/anonymize", json=body, headers={"X-Correlation-Id": "req-7"})

    assert response.status_code == 200
    assert response.headers["x-correlation-id"] == "req-7"
    assert response.json() == {
        "items": [
            {"record_id": "b", "text": "meu nome é [nome] e amei"},
            {"record_id": "a", "text": "Chegou rápido"},
            {"record_id": "c", "text": "A [nome] disse que dura"},
        ]
    }


def test_health_is_ok_when_the_real_anonymizer_loaded() -> None:
    assert build_real_client().get("/health").status_code == 200


def test_returns_503_and_keeps_health_up_when_anonymizer_is_absent() -> None:
    container = Container(
        settings=Settings(), model_version="anonymizer-rules-v1", name_anonymizer=None
    )
    client = TestClient(create_app(container), raise_server_exceptions=False)

    response = client.post(
        "/v1/anonymize",
        json={"items": [{"record_id": "0", "text": "sou a Juliana"}]},
        headers={"X-Correlation-Id": "req-8"},
    )

    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "ANONYMIZER_UNAVAILABLE"
    assert error["correlation_id"] == "req-8"
    assert "Juliana" not in response.text
    assert client.get("/health").status_code == 503
