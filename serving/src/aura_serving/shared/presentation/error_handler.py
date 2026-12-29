"""Single place that turns errors into `{"error": {code, message, correlation_id}}`.

Request text must never reach a response or a log, so validation errors drop `input`
and unexpected errors return a fixed message.
"""

import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.requests import Request

from aura_core.shared.kernel.errors import DomainError
from aura_serving.shared.presentation.correlation_id import (
    CORRELATION_ID_HEADER,
    get_correlation_id,
)

logger = logging.getLogger(__name__)

INTERNAL_ERROR_CODE = "INTERNAL_ERROR"
INTERNAL_ERROR_MESSAGE = "Unexpected error"
VALIDATION_ERROR_CODE = "VALIDATION_ERROR"

_STATUS_BY_DOMAIN_CODE: dict[str, int] = {
    "BATCH_TOO_LARGE": 413,
    "INVALID_REQUEST": 422,
    "ANONYMIZER_UNAVAILABLE": 503,
    "MODEL_UNAVAILABLE": 503,
}


def build_error_response(
    *, status_code: int, code: str, message: str, correlation_id: str
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "correlation_id": correlation_id}},
        headers={CORRELATION_ID_HEADER: correlation_id},
    )


def _handle_domain_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, DomainError):  # pragma: no cover - guaranteed by registration
        return _handle_unexpected_error(request, exc)
    return build_error_response(
        status_code=_STATUS_BY_DOMAIN_CODE.get(exc.code, 500),
        code=exc.code,
        message=exc.message,
        correlation_id=get_correlation_id(request),
    )


def _handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):  # pragma: no cover
        return _handle_unexpected_error(request, exc)
    # Only the location and error type are reported: `input`, `msg` and `ctx` can echo text.
    fields = sorted({".".join(str(part) for part in error["loc"]) for error in exc.errors()})
    return build_error_response(
        status_code=422,
        code=VALIDATION_ERROR_CODE,
        message=f"Invalid request fields: {', '.join(fields)}" if fields else "Invalid request",
        correlation_id=get_correlation_id(request),
    )


def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    correlation_id = get_correlation_id(request)
    # Exception class only: the message or traceback may contain comment text.
    logger.error(
        "unexpected_error",
        extra={"correlation_id": correlation_id, "error_type": type(exc).__name__},
    )
    return build_error_response(
        status_code=500,
        code=INTERNAL_ERROR_CODE,
        message=INTERNAL_ERROR_MESSAGE,
        correlation_id=correlation_id,
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, _handle_domain_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)
