import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from aura_serving.shared.presentation.correlation_id import (
    CorrelationIdMiddleware,
    resolve_correlation_id,
)


def build_client() -> TestClient:
    app = FastAPI()
    app.add_middleware(CorrelationIdMiddleware)

    @app.get("/ping")
    def ping() -> dict[str, str]:
        return {"status": "ok"}

    return TestClient(app)


@pytest.mark.parametrize("value", ["abc-123", "a.b_c-D", "x" * 64])
def test_keeps_safe_correlation_id(value: str) -> None:
    assert resolve_correlation_id(value) == value


@pytest.mark.parametrize("value", [None, "", "x" * 65, "has space", "bad/slash", "line\n", "é"])
def test_generates_correlation_id_when_candidate_is_unsafe(value: str | None) -> None:
    generated = resolve_correlation_id(value)

    assert generated != value
    assert len(generated) == 32


def test_returns_incoming_safe_header_on_response() -> None:
    response = build_client().get("/ping", headers={"X-Correlation-Id": "req-1"})

    assert response.headers["x-correlation-id"] == "req-1"


def test_returns_generated_header_when_request_has_none() -> None:
    response = build_client().get("/ping")

    assert len(response.headers["x-correlation-id"]) == 32
