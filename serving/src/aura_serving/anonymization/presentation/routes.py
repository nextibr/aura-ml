"""`POST /v1/anonymize`: validates, calls one use case, lets the global handler translate errors."""

from collections.abc import Callable

from fastapi import APIRouter

from aura_core.anonymization.application.anonymize_texts_use_case import AnonymizeTextsUseCase
from aura_core.anonymization.domain.errors import AnonymizerNotReadyError
from aura_core.shared.kernel.result import Err
from aura_serving.anonymization.presentation.mappers import (
    to_anonymize_input,
    to_anonymize_response,
)
from aura_serving.anonymization.presentation.schemas import AnonymizeRequest, AnonymizeResponse
from aura_serving.shared.presentation.error_schemas import (
    INTERNAL_ERROR_DESCRIPTION,
    UNAVAILABLE_DESCRIPTION,
    describe_error_responses,
)


def build_anonymize_router(
    *, get_use_case: Callable[[], AnonymizeTextsUseCase | None]
) -> APIRouter:
    router = APIRouter()

    @router.post(
        "/v1/anonymize",
        responses=describe_error_responses(
            {
                413: "Batch above ML_MAX_BATCH_SIZE (BATCH_TOO_LARGE).",
                422: "Invalid request (INVALID_REQUEST).",
                500: INTERNAL_ERROR_DESCRIPTION,
                503: UNAVAILABLE_DESCRIPTION,
            }
        ),
    )
    def anonymize(request: AnonymizeRequest) -> AnonymizeResponse:
        use_case = get_use_case()
        if use_case is None:
            # Fail closed: never return unprocessed text as if it were anonymized.
            raise AnonymizerNotReadyError("Anonymizer is not loaded")
        result = use_case.execute(to_anonymize_input(request))
        if isinstance(result, Err):
            raise result.error
        return to_anonymize_response(result.value)

    return router
