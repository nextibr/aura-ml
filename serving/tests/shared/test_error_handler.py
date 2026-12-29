import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from aura_core.anonymization.domain.errors import BatchTooLargeError
from aura_serving.shared.presentation.correlation_id import CorrelationIdMiddleware
from aura_serving.shared.presentation.error_handler import register_error_handlers

SECRET_TEXT = "texto-sensivel-do-comentario"


class Payload(BaseModel):
    text: str


def build_client() -> TestClient:
    app = FastAPI()
    app.add_middleware(CorrelationIdMiddleware)
    register_error_handlers(app)

    @app.post("/validate")
    def validate(payload: Payload) -> dict[str, str]:
        return {"text": payload.text}

    @app.get("/domain")
    def domain() -> None:
        raise BatchTooLargeError("Batch exceeds the limit")

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError(SECRET_TEXT)

    return TestClient(app, raise_server_exceptions=False)


def test_domain_error_uses_error_format_and_status() -> None:
    response = build_client().get("/domain", headers={"X-Correlation-Id": "abc"})

    assert response.status_code == 413
    assert response.json() == {
        "error": {
            "code": "BATCH_TOO_LARGE",
            "message": "Batch exceeds the limit",
            "correlation_id": "abc",
        }
    }
    assert response.headers["x-correlation-id"] == "abc"


def test_validation_error_does_not_echo_input() -> None:
    response = build_client().post("/validate", json={"text": 1, "extra": SECRET_TEXT})

    body = response.json()
    assert response.status_code == 422
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["correlation_id"] == response.headers["x-correlation-id"]
    assert "input" not in response.text
    assert SECRET_TEXT not in response.text


def test_unexpected_error_returns_internal_error_without_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.DEBUG):
        response = build_client().get("/boom")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert response.json()["error"]["correlation_id"] == response.headers["x-correlation-id"]
    assert SECRET_TEXT not in response.text
    assert SECRET_TEXT not in caplog.text
