"""TC-31 (ML side): the versioned `contracts/openapi.json` must match what the app generates."""

import copy
import importlib.util
import json
import os
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
CONTRACT_PATH = REPOSITORY_ROOT / "contracts" / "openapi.json"
EXPORT_SCRIPT_PATH = REPOSITORY_ROOT / "serving" / "scripts" / "export_openapi.py"
REGENERATE_HINT = "Run: uv run python serving/scripts/export_openapi.py"


def load_export_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("export_openapi", EXPORT_SCRIPT_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def find_first_difference(expected: Any, actual: Any, path: str = "$") -> str | None:
    """Returns a message with the JSON path of the first difference, or None if equal."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        return _first_child_difference(
            {
                f"{path}.{key}": (expected.get(key, _MISSING), actual.get(key, _MISSING))
                for key in sorted(set(expected) | set(actual))
            }
        )
    if isinstance(expected, list) and isinstance(actual, list):
        size = max(len(expected), len(actual))
        return _first_child_difference(
            {
                f"{path}[{index}]": (
                    expected[index] if index < len(expected) else _MISSING,
                    actual[index] if index < len(actual) else _MISSING,
                )
                for index in range(size)
            }
        )
    if expected != actual or type(expected) is not type(actual):
        return f"{path}: contract file has {expected!r}, app generates {actual!r}"
    return None


_MISSING = object()


def _first_child_difference(children: dict[str, tuple[Any, Any]]) -> str | None:
    for child_path, (expected, actual) in children.items():
        if actual is _MISSING:
            return f"{child_path}: present in the contract file, missing in the app"
        if expected is _MISSING:
            return f"{child_path}: present in the app, missing in the contract file"
        difference = find_first_difference(expected, actual, child_path)
        if difference is not None:
            return difference
    return None


@pytest.fixture(scope="module")
def generated() -> dict[str, Any]:
    document: dict[str, Any] = load_export_module().build_openapi_document()
    return document


@pytest.fixture(scope="module")
def versioned() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    return document


def test_tc_31_versioned_openapi_matches_generated_document(
    versioned: dict[str, Any], generated: dict[str, Any]
) -> None:
    difference = find_first_difference(versioned, generated)

    assert difference is None, f"OpenAPI contract drift at {difference}. {REGENERATE_HINT}"


def test_tc_31_versioned_file_is_byte_identical_to_exporter_output(
    generated: dict[str, Any],
) -> None:
    raw = CONTRACT_PATH.read_bytes()

    assert raw.decode("utf-8") == load_export_module().render_openapi(generated)
    assert b"\r" not in raw
    assert raw.endswith(b"\n")


def test_tc_31_drift_reports_route_and_field_of_first_difference(
    versioned: dict[str, Any], generated: dict[str, Any]
) -> None:
    tampered = copy.deepcopy(versioned)
    tampered["paths"]["/v1/anonymize"]["post"]["responses"].pop("413")

    difference = find_first_difference(tampered, generated)

    assert difference is not None
    assert difference.startswith("$.paths./v1/anonymize.post.responses.413")


def test_tc_31_drift_in_a_schema_field_is_reported_with_its_path(
    versioned: dict[str, Any], generated: dict[str, Any]
) -> None:
    tampered = copy.deepcopy(versioned)
    tampered["components"]["schemas"]["AnonymizeItem"]["properties"]["record_id"]["type"] = (
        "integer"
    )

    difference = find_first_difference(tampered, generated)

    assert difference is not None
    assert "$.components.schemas.AnonymizeItem.properties.record_id.type" in difference


def test_tc_31_contract_covers_health_and_anonymize_only(versioned: dict[str, Any]) -> None:
    assert sorted(versioned["paths"]) == ["/health", "/v1/anonymize"]


def test_tc_31_anonymize_documents_413_422_and_503_with_error_schema(
    versioned: dict[str, Any],
) -> None:
    responses = versioned["paths"]["/v1/anonymize"]["post"]["responses"]
    error_ref = "#/components/schemas/ErrorResponse"

    for status in ("413", "422", "503"):
        assert status in responses
        assert responses[status]["content"]["application/json"]["schema"]["$ref"] == error_ref

    schemas = versioned["components"]["schemas"]
    assert schemas["ErrorResponse"]["required"] == ["error"]
    assert schemas["ErrorResponse"]["properties"]["error"]["$ref"] == (
        "#/components/schemas/ErrorBody"
    )
    assert set(schemas["ErrorBody"]["required"]) == {"code", "message", "correlation_id"}
    assert set(schemas["ErrorBody"]["properties"]) == {"code", "message", "correlation_id"}


def test_tc_31_anonymize_documents_batch_limit_on_413(versioned: dict[str, Any]) -> None:
    description = versioned["paths"]["/v1/anonymize"]["post"]["responses"]["413"]["description"]

    assert "ML_MAX_BATCH_SIZE" in description


def test_tc_31_generated_document_ignores_environment_variables(
    generated: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(os.environ, "ML_MAX_BATCH_SIZE", "7")

    assert load_export_module().build_openapi_document() == generated


def test_tc_31_exporter_writes_to_the_given_path(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "openapi.json"

    exit_code = load_export_module().main([str(target)])

    assert exit_code == 0
    assert target.read_bytes() == CONTRACT_PATH.read_bytes()
