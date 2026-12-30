import json
from pathlib import Path

CORPUS_PATH = (
    Path(__file__).resolve().parents[2] / "contracts" / "anonymization-corpus" / "cases.jsonl"
)
REQUIRED_FIELDS = {"id", "category", "input", "expected"}
ALLOWED_FIELDS = REQUIRED_FIELDS | {"raw"}
REQUIRED_CATEGORIES = {
    "name_after_trigger",
    "capitalized_first_name",
    "beauty_term_not_name",
    "emoji",
    "masked_pii",
    "no_name",
    "multiple_names",
}


def _load_cases() -> list[dict[str, str]]:
    raw_bytes = CORPUS_PATH.read_bytes()
    assert not raw_bytes.startswith(b"\xef\xbb\xbf"), "corpus must be UTF-8 without BOM"
    assert b"\r" not in raw_bytes, "corpus must use LF line endings"
    lines = raw_bytes.decode("utf-8").split("\n")
    assert lines[-1] == "", "corpus must end with a newline"
    return [json.loads(line) for line in lines[:-1]]


def test_corpus_has_at_least_forty_cases() -> None:
    assert len(_load_cases()) >= 40


def test_corpus_cases_have_expected_fields() -> None:
    for case in _load_cases():
        assert REQUIRED_FIELDS <= case.keys() <= ALLOWED_FIELDS, case["id"]
        assert all(isinstance(value, str) for value in case.values()), case["id"]
        assert case["input"] != "", case["id"]


def test_corpus_ids_are_unique() -> None:
    ids = [case["id"] for case in _load_cases()]
    assert len(ids) == len(set(ids))


def test_corpus_covers_every_category() -> None:
    categories = {case["category"] for case in _load_cases()}
    assert categories == REQUIRED_CATEGORIES
