from collections.abc import Sequence

import pytest

from aura_core.anonymization.application.anonymize_texts_use_case import AnonymizeTextsUseCase
from aura_core.anonymization.application.dto import AnonymizeTextsInput
from aura_core.anonymization.domain.entities import AnonymizedText, RecordId, TextToAnonymize
from aura_core.anonymization.domain.errors import BatchTooLargeError, InvalidRequestError
from aura_core.anonymization.domain.rules import MAX_TEXT_LENGTH
from aura_core.shared.kernel.result import Err, Ok
from aura_core.testing.fake_name_anonymizer import FakeNameAnonymizer

SECRET = "segredo-da-Maria"


class RecordingAnonymizer:
    def __init__(self) -> None:
        self.calls = 0

    def anonymize_names(self, texts: Sequence[str]) -> list[AnonymizedText]:
        self.calls += 1
        return [AnonymizedText(t.upper()) for t in texts]


def _item(record_id: str, text: str) -> TextToAnonymize:
    return TextToAnonymize(record_id=RecordId(record_id), text=text)


def _use_case(max_batch_size: int = 3) -> AnonymizeTextsUseCase:
    return AnonymizeTextsUseCase(FakeNameAnonymizer(), max_batch_size)


def test_preserves_order_and_record_id() -> None:
    items = (_item("c", "um"), _item("a", "dois"), _item("b", "três"))
    result = AnonymizeTextsUseCase(RecordingAnonymizer(), 3).execute(AnonymizeTextsInput(items))
    assert isinstance(result, Ok)
    assert [i.record_id for i in result.value.items] == ["c", "a", "b"]
    assert [i.text for i in result.value.items] == ["UM", "DOIS", "TRÊS"]


def test_empty_batch_is_invalid() -> None:
    result = _use_case().execute(AnonymizeTextsInput(()))
    assert isinstance(result, Err)
    assert isinstance(result.error, InvalidRequestError)
    assert result.error.reason == "EMPTY_BATCH"


def test_batch_over_limit_is_rejected_without_calling_anonymizer() -> None:
    anonymizer = RecordingAnonymizer()
    items = tuple(_item(str(i), "x") for i in range(4))
    result = AnonymizeTextsUseCase(anonymizer, 3).execute(AnonymizeTextsInput(items))
    assert isinstance(result, Err)
    assert isinstance(result.error, BatchTooLargeError)
    assert result.error.code == "BATCH_TOO_LARGE"
    assert (result.error.size, result.error.max_size) == (4, 3)
    assert anonymizer.calls == 0


def test_batch_exactly_at_limit_is_accepted() -> None:
    items = tuple(_item(str(i), "x") for i in range(3))
    assert isinstance(_use_case().execute(AnonymizeTextsInput(items)), Ok)


def test_duplicate_record_id_rejects_whole_batch() -> None:
    anonymizer = RecordingAnonymizer()
    items = (_item("a", "x"), _item("b", "y"), _item("a", "z"))
    result = AnonymizeTextsUseCase(anonymizer, 3).execute(AnonymizeTextsInput(items))
    assert isinstance(result, Err)
    assert isinstance(result.error, InvalidRequestError)
    assert (result.error.reason, result.error.index) == ("DUPLICATE_RECORD_ID", 2)
    assert anonymizer.calls == 0


def test_empty_text_is_invalid_with_index() -> None:
    result = _use_case().execute(AnonymizeTextsInput((_item("a", "x"), _item("b", ""))))
    assert isinstance(result, Err)
    assert isinstance(result.error, InvalidRequestError)
    assert (result.error.reason, result.error.index) == ("EMPTY_TEXT", 1)


def test_text_over_max_length_is_invalid() -> None:
    result = _use_case().execute(AnonymizeTextsInput((_item("a", "x" * (MAX_TEXT_LENGTH + 1)),)))
    assert isinstance(result, Err)
    assert isinstance(result.error, InvalidRequestError)
    assert (result.error.reason, result.error.index) == ("TEXT_TOO_LONG", 0)


def test_text_of_exactly_max_length_is_accepted() -> None:
    result = _use_case().execute(AnonymizeTextsInput((_item("a", "x" * MAX_TEXT_LENGTH),)))
    assert isinstance(result, Ok)


def test_length_counts_code_points_not_utf16_units() -> None:
    # 2000 emoji = 2000 code points (4000 UTF-16 units): accepted by the ML per R9.1.
    result = _use_case().execute(AnonymizeTextsInput((_item("a", "😍" * MAX_TEXT_LENGTH),)))
    assert isinstance(result, Ok)


@pytest.mark.parametrize(
    "items",
    [
        (_item("a", SECRET), _item("a", "y")),
        (_item("a", SECRET + "x" * MAX_TEXT_LENGTH),),
    ],
)
def test_error_messages_never_contain_the_text(items: tuple[TextToAnonymize, ...]) -> None:
    result = _use_case().execute(AnonymizeTextsInput(items))
    assert isinstance(result, Err)
    assert SECRET not in result.error.message
    assert SECRET not in repr(result.error.args)


def test_batch_too_large_message_never_contains_the_text() -> None:
    items = tuple(_item(str(i), SECRET) for i in range(4))
    result = _use_case().execute(AnonymizeTextsInput(items))
    assert isinstance(result, Err)
    assert SECRET not in result.error.message
