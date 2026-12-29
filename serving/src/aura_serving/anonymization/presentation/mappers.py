"""Mapping between HTTP schemas and the use case DTOs."""

from aura_core.anonymization.application.dto import AnonymizeTextsInput, AnonymizeTextsOutput
from aura_core.anonymization.domain.entities import RecordId, TextToAnonymize
from aura_serving.anonymization.presentation.schemas import (
    AnonymizeItem,
    AnonymizeRequest,
    AnonymizeResponse,
)


def to_anonymize_input(request: AnonymizeRequest) -> AnonymizeTextsInput:
    return AnonymizeTextsInput(
        items=tuple(
            TextToAnonymize(record_id=RecordId(item.record_id), text=item.text)
            for item in request.items
        )
    )


def to_anonymize_response(output: AnonymizeTextsOutput) -> AnonymizeResponse:
    return AnonymizeResponse(
        items=[AnonymizeItem(record_id=item.record_id, text=item.text) for item in output.items]
    )
