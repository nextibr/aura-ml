import dataclasses

import pytest

from aura_core.anonymization.domain.entities import RecordId, TextToAnonymize
from aura_core.anonymization.domain.errors import (
    AnonymizerNotReadyError,
    BatchTooLargeError,
    InvalidRequestError,
)
from aura_core.shared.kernel.errors import DomainError
from aura_core.shared.kernel.result import Err, Ok


def test_domain_errors_have_stable_codes() -> None:
    assert BatchTooLargeError("x").code == "BATCH_TOO_LARGE"
    assert InvalidRequestError("x").code == "INVALID_REQUEST"
    assert AnonymizerNotReadyError("x").code == "ANONYMIZER_UNAVAILABLE"
    assert isinstance(BatchTooLargeError("x"), DomainError)


def test_entities_are_frozen() -> None:
    item = TextToAnonymize(record_id=RecordId("a"), text="oi")
    with pytest.raises(dataclasses.FrozenInstanceError):
        item.text = "x"  # type: ignore[misc]


def test_result_variants_hold_value_or_error() -> None:
    assert Ok(1).value == 1
    assert Err(InvalidRequestError("bad")).error.message == "bad"
