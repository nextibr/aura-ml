"""`GET /health`: readiness of the service, reported through the global error format."""

from collections.abc import Callable

from fastapi import APIRouter

from aura_core.anonymization.domain.errors import AnonymizerNotReadyError


def build_health_router(*, is_ready: Callable[[], bool], model_version: str) -> APIRouter:
    router = APIRouter()

    @router.get("/health")
    def get_health() -> dict[str, str]:
        if not is_ready():
            raise AnonymizerNotReadyError("Anonymizer is not loaded")
        return {"status": "ok", "model_version": model_version}

    return router
