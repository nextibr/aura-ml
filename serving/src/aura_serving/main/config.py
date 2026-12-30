"""Validated runtime configuration. The only module that reads `os.environ`."""

import os
from collections.abc import Mapping
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError

DEFAULT_MAX_BATCH_SIZE = 100
MIN_MAX_BATCH_SIZE = 1
MAX_MAX_BATCH_SIZE = 1000
MAX_BATCH_SIZE_VARIABLE = "ML_MAX_BATCH_SIZE"


class InvalidSettingsError(Exception):
    """Boot-time configuration failure. The message never echoes variable values."""


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    max_batch_size: Annotated[
        int, Field(ge=MIN_MAX_BATCH_SIZE, le=MAX_MAX_BATCH_SIZE)
    ] = DEFAULT_MAX_BATCH_SIZE


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    source = os.environ if environ is None else environ
    raw_batch_size = source.get(MAX_BATCH_SIZE_VARIABLE)
    values: dict[str, object] = {}
    if raw_batch_size is not None:
        values["max_batch_size"] = raw_batch_size
    try:
        return Settings.model_validate(values, strict=False)
    except ValidationError as exc:
        invalid = sorted(str(error["loc"][0]) for error in exc.errors())
        raise InvalidSettingsError(f"Invalid configuration: {', '.join(invalid)}") from None
