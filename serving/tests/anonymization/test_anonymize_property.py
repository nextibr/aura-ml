"""Property 10: invalid batches are rejected whole and the text never leaks to logs or errors.

Texts embed a synthetic random marker so a leak is detectable without colliding with
system messages.
"""

import logging
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from aura_core.anonymization.domain.rules import MAX_TEXT_LENGTH
from aura_serving.main.config import Settings
from aura_serving.main.container import build_container
from aura_serving.main.create_app import create_app

SMALL_MAX_BATCH_SIZE = 4
MIN_LEAK_FRAGMENT = 8
MARKER_ALPHABET = "bcdfghjklmnpqrstvwxz0123456789"

markers = st.text(alphabet=MARKER_ALPHABET, min_size=16, max_size=24).map(lambda raw: f"zx{raw}")


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    container = build_container(Settings(max_batch_size=SMALL_MAX_BATCH_SIZE))
    yield TestClient(create_app(container), raise_server_exceptions=False)


def _item(index: int, text: str) -> dict[str, str]:
    return {"record_id": f"r{index}", "text": text}


def _fragments(text: str) -> list[str]:
    """Substrings of 8+ characters spread over the text (the whole text included)."""
    if len(text) < MIN_LEAK_FRAGMENT:
        return [text] if text else []
    step = max(1, len(text) // 12)
    windows = [text[i : i + MIN_LEAK_FRAGMENT] for i in range(0, len(text) - 7, step)]
    return [text, *windows]


def _assert_no_leak(texts: list[str], response_text: str, log_text: str) -> None:
    for text in texts:
        for fragment in _fragments(text):
            assert fragment not in response_text
            assert fragment not in log_text


@st.composite
def invalid_batches(draw: st.DrawFn) -> tuple[dict[str, Any], int, str, list[str]]:
    """Returns (body, expected status, expected error code, sent texts)."""
    marker = draw(markers)
    kind = draw(st.sampled_from(["too_large", "duplicate", "empty_text", "too_long", "empty"]))

    if kind == "empty":
        return {"items": []}, 422, "INVALID_REQUEST", []

    if kind == "too_large":
        size = draw(st.integers(SMALL_MAX_BATCH_SIZE + 1, SMALL_MAX_BATCH_SIZE + 6))
        texts = [f"{marker} comentario {i}" for i in range(size)]
        return {"items": [_item(i, t) for i, t in enumerate(texts)]}, 413, "BATCH_TOO_LARGE", texts

    if kind == "duplicate":
        size = draw(st.integers(2, SMALL_MAX_BATCH_SIZE))
        texts = [f"{marker} produto {i}" for i in range(size)]
        items = [_item(i, t) for i, t in enumerate(texts)]
        items[draw(st.integers(1, size - 1))]["record_id"] = "r0"
        return {"items": items}, 422, "INVALID_REQUEST", texts

    if kind == "empty_text":
        size = draw(st.integers(1, SMALL_MAX_BATCH_SIZE))
        position = draw(st.integers(0, size - 1))
        texts = [f"{marker} chegou {i}" for i in range(size)]
        texts[position] = ""
        return {"items": [_item(i, t) for i, t in enumerate(texts)]}, 422, "INVALID_REQUEST", texts

    extra = draw(st.integers(1, 200))
    long_text = (f"{marker} " * (MAX_TEXT_LENGTH // len(marker) + 2))[: MAX_TEXT_LENGTH + extra]
    texts = [f"{marker} curto", long_text]
    return {"items": [_item(i, t) for i, t in enumerate(texts)]}, 422, "INVALID_REQUEST", texts


# Feature: ingestion-module, Property 10: ML rejects invalid batches whole and never leaks text
# **Validates: Requirements 9.3, 9.4, 9.5**
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(case=invalid_batches())
def test_invalid_batch_is_rejected_whole_without_leaking_text(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
    case: tuple[dict[str, Any], int, str, list[str]],
) -> None:
    body, expected_status, expected_code, texts = case
    caplog.clear()
    with caplog.at_level(logging.DEBUG):
        response = client.post("/v1/anonymize", json=body)

    assert response.status_code == expected_status
    payload = response.json()
    assert set(payload) == {"error"}  # no partial items
    assert payload["error"]["code"] == expected_code
    assert payload["error"]["correlation_id"]
    log_text = "\n".join(
        f"{record.getMessage()} {record.__dict__} {record.exc_text or ''}"
        for record in caplog.records
    )
    _assert_no_leak(texts, response.text, log_text)


# Feature: ingestion-module, Property 10: valid requests do not write the text to logs
# **Validates: Requirements 9.5**
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    batch_markers=st.lists(markers, min_size=1, max_size=SMALL_MAX_BATCH_SIZE, unique=True),
)
def test_valid_batch_does_not_write_text_to_logs(
    client: TestClient, caplog: pytest.LogCaptureFixture, batch_markers: list[str]
) -> None:
    texts = [f"{marker} chegou rapido" for marker in batch_markers]
    caplog.clear()
    with caplog.at_level(logging.DEBUG):
        response = client.post(
            "/v1/anonymize", json={"items": [_item(i, t) for i, t in enumerate(texts)]}
        )

    assert response.status_code == 200
    assert [item["record_id"] for item in response.json()["items"]] == [
        f"r{i}" for i in range(len(texts))
    ]
    log_text = "\n".join(
        f"{record.getMessage()} {record.__dict__} {record.exc_text or ''}"
        for record in caplog.records
    )
    _assert_no_leak(texts, "", log_text)
