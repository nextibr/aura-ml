"""`GET /health`: readiness of the service, reported through the global error format."""

from collections.abc import Callable

from fastapi import APIRouter

from aura_core.anonymization.domain.errors import AnonymizerNotReadyError
from aura_serving.shared.presentation.error_schemas import (
    INTERNAL_ERROR_DESCRIPTION,
    UNAVAILABLE_DESCRIPTION,
    describe_error_responses,
)


def build_health_router(*, is_ready: Callable[[], bool], model_version: str) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/health",
        responses=describe_error_responses(
            {500: INTERNAL_ERROR_DESCRIPTION, 503: UNAVAILABLE_DESCRIPTION}
        ),
    )
    def get_health() -> dict[str, str]:
        if not is_ready():
            raise AnonymizerNotReadyError("Anonymizer is not loaded")
        return {"status": "ok", "model_version": model_version}

    return router
