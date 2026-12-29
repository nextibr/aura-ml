"""FastAPI application factory. Importing this module creates no app and loads nothing."""

from fastapi import FastAPI

from aura_serving.anonymization.presentation.routes import build_anonymize_router
from aura_serving.main.container import Container, build_container
from aura_serving.shared.presentation.correlation_id import CorrelationIdMiddleware
from aura_serving.shared.presentation.error_handler import register_error_handlers
from aura_serving.shared.presentation.health_routes import build_health_router


def create_app(container: Container | None = None) -> FastAPI:
    resolved = build_container() if container is None else container

    app = FastAPI(title="AURA ML")
    app.add_middleware(CorrelationIdMiddleware)
    register_error_handlers(app)
    app.include_router(
        build_health_router(
            is_ready=lambda: resolved.is_anonymizer_ready,
            model_version=resolved.model_version,
        )
    )
    app.include_router(build_anonymize_router(get_use_case=resolved.get_anonymize_texts_use_case))
    return app
