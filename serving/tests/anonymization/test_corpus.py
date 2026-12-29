"""TC-18: the shared anonymization corpus run against the real service.

(U) use case with the real rule-based anonymizer and gazetteer.
(H) `POST /v1/anonymize` through the FastAPI TestClient, one case per request.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from aura_core.anonymization.application.anonymize_texts_use_case import AnonymizeTextsUseCase
from aura_core.anonymization.application.dto import AnonymizeTextsInput
from aura_core.anonymization.domain.entities import RecordId, TextToAnonymize
from aura_core.shared.kernel.result import Ok
from aura_serving.anonymization.infrastructure.rule_based_name_anonymizer import (
    RuleBasedNameAnonymizer,
    load_first_names,
)
from aura_serving.main.config import Settings
from aura_serving.main.container import build_container
from aura_serving.main.create_app import create_app

CORPUS_PATH = (
    Path(__file__).resolve().parents[3] / "contracts" / "anonymization-corpus" / "cases.jsonl"
)
EXPECTED_MIN_CASES = 52


def _read_cases() -> list[dict[str, str]]:
    text = CORPUS_PATH.read_text(encoding="utf-8")
    return [json.loads(line) for line in text.split("\n") if line.strip()]


CASES = _read_cases()


def test_tc_18_corpus_has_at_least_the_expected_number_of_cases() -> None:
    assert len(CASES) >= EXPECTED_MIN_CASES


def test_tc_18_tested_cases_are_exactly_the_cases_in_the_file() -> None:
    file_ids = [line_case["id"] for line_case in _read_cases()]
    parametrized_ids = [case["id"] for case in CASES]
    assert parametrized_ids == file_ids
    assert len(set(file_ids)) == len(file_ids)


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_tc_18_use_case_matches_corpus(case: dict[str, str]) -> None:
    use_case = AnonymizeTextsUseCase(
        RuleBasedNameAnonymizer(load_first_names()), max_batch_size=Settings().max_batch_size
    )

    result = use_case.execute(
        AnonymizeTextsInput(items=(TextToAnonymize(RecordId(case["id"]), case["input"]),))
    )

    assert isinstance(result, Ok)
    assert [item.text for item in result.value.items] == [case["expected"]]


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app(build_container(Settings())), raise_server_exceptions=False)


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_tc_18_http_endpoint_matches_corpus(client: TestClient, case: dict[str, str]) -> None:
    response = client.post(
        "/v1/anonymize",
        json={"items": [{"record_id": case["id"], "text": case["input"]}]},
    )

    assert response.status_code == 200
    assert response.json() == {"items": [{"record_id": case["id"], "text": case["expected"]}]}
