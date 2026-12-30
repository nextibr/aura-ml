"""OpenAPI documentation of the error format produced by `error_handler.py`."""

from typing import Any

from pydantic import BaseModel, ConfigDict


class ErrorBody(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str
    message: str
    correlation_id: str


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    error: ErrorBody


def describe_error_responses(descriptions: dict[int, str]) -> dict[int | str, dict[str, Any]]:
    return {
        status_code: {"model": ErrorResponse, "description": description}
        for status_code, description in descriptions.items()
    }


INTERNAL_ERROR_DESCRIPTION = "Unexpected failure (INTERNAL_ERROR)."
UNAVAILABLE_DESCRIPTION = (
    "Model or anonymizer not loaded (ANONYMIZER_UNAVAILABLE, MODEL_UNAVAILABLE)."
)
