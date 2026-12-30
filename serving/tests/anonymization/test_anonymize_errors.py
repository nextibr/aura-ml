"""HTTP error contract of `POST /v1/anonymize` (TC-21, R9.3-R9.9)."""

import logging
import re
from collections.abc import Sequence

import pytest
from fastapi.testclient import TestClient

from aura_core.anonymization.domain.rules import MAX_TEXT_LENGTH
from aura_serving.main.config import Settings
from aura_serving.main.container import Container
from aura_serving.main.create_app import create_app

MARKER = "zzmarkerzz-comentario-sigiloso"
SAFE_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
ERROR_KEYS = {"code", "message", "correlation_id"}
UPPER_SNAKE_CASE = re.compile(r"[A-Z][A-Z0-9]*(_[A-Z0-9]+)*")


class CountingAnonymizer:
    def __init__(self) -> None:
        self.calls = 0

    def anonymize_names(self, texts: Sequence[str]) -> list[str]:
        self.calls += 1
        return list(texts)


class ExplodingAnonymizer:
    def anonymize_names(self, texts: Sequence[str]) -> list[str]:
        raise RuntimeError(f"failed on {texts[0]}")


def build_client(anonymizer: object | None, *, max_batch_size: int = 100) -> TestClient:
    container = Container(
        settings=Settings(max_batch_size=max_batch_size),
        model_version="anonymizer-rules-v1",
        name_anonymizer=anonymizer,  # type: ignore[arg-type]
    )
    return TestClient(create_app(container), raise_server_exceptions=False)


def item(record_id: str, text: str = MARKER) -> dict[str, str]:
    return {"record_id": record_id, "text": text}


def assert_error_contract(response_headers_id: str, body: dict[str, object]) -> dict[str, str]:
    assert set(body) == {"error"}
    error = body["error"]
    assert isinstance(error, dict)
    assert set(error) == ERROR_KEYS
    assert UPPER_SNAKE_CASE.fullmatch(error["code"])
    assert error["correlation_id"] == response_headers_id
    return error


def test_tc_21_returns_413_batch_too_large_without_running_the_anonymizer() -> None:
    anonymizer = CountingAnonymizer()
    client = build_client(anonymizer, max_batch_size=2)

    response = client.post("/v1/anonymize", json={"items": [item("a"), item("b"), item("c")]})

    assert response.status_code == 413
    error = assert_error_contract(response.headers["x-correlation-id"], response.json())
    assert error["code"] == "BATCH_TOO_LARGE"
    assert anonymizer.calls == 0
    assert MARKER not in response.text


def test_tc_21_accepts_a_batch_exactly_at_the_limit() -> None:
    anonymizer = CountingAnonymizer()
    client = build_client(anonymizer, max_batch_size=2)

    response = client.post("/v1/anonymize", json={"items": [item("a"), item("b")]})

    assert response.status_code == 200
    assert anonymizer.calls == 1


# R9.5 and the design contract: every invalid body is 422 INVALID_REQUEST, whether
# Pydantic (shape) or the use case (empty, too long, duplicate) rejects it.
@pytest.mark.parametrize(
    ("body", "expected_code"),
    [
        pytest.param({}, "INVALID_REQUEST", id="missing-items"),
        pytest.param({"items": [{"record_id": "a"}]}, "INVALID_REQUEST", id="missing-text"),
        pytest.param({"items": [{"text": MARKER}]}, "INVALID_REQUEST", id="missing-record-id"),
        pytest.param(
            {"items": [{**item("a"), "extra": MARKER}]}, "INVALID_REQUEST", id="extra-item-field"
        ),
        pytest.param({"items": [item("a")], "extra": MARKER}, "INVALID_REQUEST", id="extra-root"),
        pytest.param(
            {"items": [{"record_id": "a", "text": 123}]}, "INVALID_REQUEST", id="text-int"
        ),
        pytest.param({"items": MARKER}, "INVALID_REQUEST", id="items-not-a-list"),
        pytest.param({"items": [item("id com espaço")]}, "INVALID_REQUEST", id="invalid-record-id"),
        pytest.param({"items": [item("x" * 65)]}, "INVALID_REQUEST", id="record-id-too-long"),
        pytest.param({"items": []}, "INVALID_REQUEST", id="empty-batch"),
        pytest.param({"items": [item("a", "")]}, "INVALID_REQUEST", id="empty-text"),
        pytest.param(
            {"items": [item("a", MARKER * 200 + "x" * MAX_TEXT_LENGTH)]},
            "INVALID_REQUEST",
            id="text-too-long",
        ),
        pytest.param(
            {"items": [item("a"), item("a")]}, "INVALID_REQUEST", id="duplicate-record-id"
        ),
    ],
)
def test_tc_21_returns_422_without_echoing_input(
    body: dict[str, object], expected_code: str
) -> None:
    anonymizer = CountingAnonymizer()
    client = build_client(anonymizer)

    response = client.post("/v1/anonymize", json=body)

    assert response.status_code == 422
    error = assert_error_contract(response.headers["x-correlation-id"], response.json())
    assert error["code"] == expected_code
    assert "input" not in response.json()["error"]
    assert "input" not in response.text
    assert MARKER not in response.text
    assert anonymizer.calls == 0


def test_tc_21_returns_503_when_the_anonymizer_is_not_loaded() -> None:
    client = build_client(None)

    response = client.post(
        "/v1/anonymize", json={"items": [item("a")]}, headers={"X-Correlation-Id": "req-503"}
    )

    assert response.status_code == 503
    error = assert_error_contract(response.headers["x-correlation-id"], response.json())
    assert error["code"] == "ANONYMIZER_UNAVAILABLE"
    assert error["correlation_id"] == "req-503"
    assert MARKER not in response.text


def test_tc_21_health_returns_503_when_the_anonymizer_is_not_loaded() -> None:
    response = build_client(None).get("/health")

    assert response.status_code == 503
    error = assert_error_contract(response.headers["x-correlation-id"], response.json())
    assert error["code"] == "ANONYMIZER_UNAVAILABLE"


def test_tc_21_returns_500_internal_error_without_text_in_body_or_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    client = build_client(ExplodingAnonymizer())

    with caplog.at_level(logging.DEBUG):
        response = client.post("/v1/anonymize", json={"items": [item("a")]})

    assert response.status_code == 500
    error = assert_error_contract(response.headers["x-correlation-id"], response.json())
    assert error["code"] == "INTERNAL_ERROR"
    assert MARKER not in response.text
    assert MARKER not in caplog.text
    assert all(MARKER not in str(record.__dict__) for record in caplog.records)


def _responses_by_status(client: TestClient, headers: dict[str, str]) -> list[tuple[int, object]]:
    ok = client.post("/v1/anonymize", json={"items": [item("a")]}, headers=headers)
    too_large = client.post(
        "/v1/anonymize", json={"items": [item("a"), item("b"), item("c")]}, headers=headers
    )
    invalid = client.post("/v1/anonymize", json={}, headers=headers)
    return [(r.status_code, r) for r in (ok, too_large, invalid)]


def test_tc_21_echoes_a_safe_correlation_id_in_header_and_error_body() -> None:
    client = build_client(CountingAnonymizer(), max_batch_size=2)

    for status, response in _responses_by_status(client, {"X-Correlation-Id": "req-safe.1_A"}):
        assert response.headers["x-correlation-id"] == "req-safe.1_A"  # type: ignore[attr-defined]
        if status != 200:
            assert response.json()["error"]["correlation_id"] == "req-safe.1_A"  # type: ignore[attr-defined]


@pytest.mark.parametrize("unsafe", ["has space", "a/b", "x" * 65, "nome<script>", "ação"], ids=repr)
def test_tc_21_replaces_an_unsafe_correlation_id(unsafe: str) -> None:
    client = build_client(CountingAnonymizer(), max_batch_size=2)
    headers = {"X-Correlation-Id": unsafe.encode("utf-8")}  # type: ignore[dict-item]

    for status, response in _responses_by_status(client, headers):
        returned = response.headers["x-correlation-id"]  # type: ignore[attr-defined]
        assert SAFE_ID.fullmatch(returned)
        assert returned != unsafe
        if status != 200:
            assert response.json()["error"]["correlation_id"] == returned  # type: ignore[attr-defined]


def test_tc_21_generates_a_correlation_id_when_the_header_is_absent() -> None:
    client = build_client(CountingAnonymizer(), max_batch_size=2)

    for status, response in _responses_by_status(client, {}):
        returned = response.headers["x-correlation-id"]  # type: ignore[attr-defined]
        assert SAFE_ID.fullmatch(returned)
        if status != 200:
            assert response.json()["error"]["correlation_id"] == returned  # type: ignore[attr-defined]


def test_tc_21_generates_distinct_ids_for_requests_without_the_header() -> None:
    client = build_client(CountingAnonymizer())

    first = client.get("/health").headers["x-correlation-id"]
    second = client.get("/health").headers["x-correlation-id"]

    assert first != second
