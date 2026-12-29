import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st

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


@pytest.mark.parametrize("value", [None, "", "x" * 65, "has space", "bad/slash", "line\n", "Ã©"])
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


_CLIENT = build_client()


# Feature: ingestion-module, Property 11: Correlation id do ML
# Validates: Requirements 9.7, 9.8, 9.9
_SAFE_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,64}")
_HEADER_SAFE_CHARACTERS = st.characters(min_codepoint=0x21, max_codepoint=0x7E)
_header_candidates = st.one_of(
    st.text(alphabet=_HEADER_SAFE_CHARACTERS, min_size=1, max_size=100),
    st.text(alphabet="abcXYZ019._-", min_size=1, max_size=64),
)


@settings(max_examples=100)
@given(candidate=st.text())
def test_property_resolved_id_is_candidate_when_safe_else_new_safe_value(
    candidate: str,
) -> None:
    resolved = resolve_correlation_id(candidate)

    assert _SAFE_PATTERN.fullmatch(resolved) or len(resolved) == 32
    if _SAFE_PATTERN.fullmatch(candidate):
        assert resolved == candidate
    else:
        assert resolved != candidate
        assert _SAFE_PATTERN.fullmatch(resolved)


@settings(max_examples=100)
@given(candidate=_header_candidates)
def test_property_response_header_follows_the_safe_pattern_rule(candidate: str) -> None:
    response = _CLIENT.get("/ping", headers={"X-Correlation-Id": candidate})

    returned = response.headers["x-correlation-id"]
    assert _SAFE_PATTERN.fullmatch(returned)
    if _SAFE_PATTERN.fullmatch(candidate):
        assert returned == candidate
    else:
        assert returned != candidate
