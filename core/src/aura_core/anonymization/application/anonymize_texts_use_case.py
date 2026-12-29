"""Removes person names from a batch of texts already masked by stage 1."""

from aura_core.anonymization.application.dto import AnonymizeTextsInput, AnonymizeTextsOutput
from aura_core.anonymization.domain.entities import AnonymizedItem, RecordId
from aura_core.anonymization.domain.errors import BatchTooLargeError, InvalidRequestError
from aura_core.anonymization.domain.ports import NameAnonymizer
from aura_core.anonymization.domain.rules import MAX_TEXT_LENGTH
from aura_core.shared.kernel.errors import DomainError
from aura_core.shared.kernel.result import Err, Ok, Result


class AnonymizeTextsUseCase:
    def __init__(self, anonymizer: NameAnonymizer, max_batch_size: int) -> None:
        self._anonymizer = anonymizer
        self._max_batch_size = max_batch_size

    def execute(self, input: AnonymizeTextsInput) -> Result[AnonymizeTextsOutput, DomainError]:
        error = self._validate(input)
        if error is not None:
            return Err(error)

        anonymized = self._anonymizer.anonymize_names([item.text for item in input.items])
        if len(anonymized) != len(input.items):
            # Infrastructure contract violation, not a business error. Never partial.
            raise RuntimeError("anonymizer returned a different number of items")

        items = tuple(
            AnonymizedItem(record_id=source.record_id, text=text)
            for source, text in zip(input.items, anonymized, strict=True)
        )
        return Ok(AnonymizeTextsOutput(items=items))

    def _validate(self, input: AnonymizeTextsInput) -> DomainError | None:
        size = len(input.items)
        if size > self._max_batch_size:
            return BatchTooLargeError(
                f"batch has {size} texts, maximum is {self._max_batch_size}",
                size=size,
                max_size=self._max_batch_size,
            )
        if size == 0:
            return InvalidRequestError("batch is empty", reason="EMPTY_BATCH")

        seen: set[RecordId] = set()
        for index, item in enumerate(input.items):
            if item.record_id in seen:
                return InvalidRequestError(
                    f"duplicate record_id at index {index}",
                    reason="DUPLICATE_RECORD_ID",
                    index=index,
                )
            seen.add(item.record_id)
            if not item.text:
                return InvalidRequestError(
                    f"text at index {index} is empty", reason="EMPTY_TEXT", index=index
                )
            if len(item.text) > MAX_TEXT_LENGTH:
                return InvalidRequestError(
                    f"text at index {index} exceeds {MAX_TEXT_LENGTH} characters",
                    reason="TEXT_TOO_LONG",
                    index=index,
                )
        return None
