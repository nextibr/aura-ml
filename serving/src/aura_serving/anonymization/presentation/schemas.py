"""HTTP schemas of `POST /v1/anonymize` (snake_case JSON).

Text length and emptiness are not checked here: the use case rejects them with
`INVALID_REQUEST`, so the code stays stable and no text reaches an error body.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from aura_core.anonymization.domain.rules import MAX_TEXT_LENGTH

RecordIdField = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9._-]{1,64}$")]

# Documentation only: `maxLength` is not enforced by Pydantic (the use case enforces it),
# so the error code and the behavior stay the same.
TextField = Annotated[
    str,
    Field(
        description=f"Masked text, 1 to {MAX_TEXT_LENGTH} characters.",
        json_schema_extra={"maxLength": MAX_TEXT_LENGTH},
    ),
]


class AnonymizeItem(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    record_id: RecordIdField
    text: TextField


class AnonymizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[AnonymizeItem] = Field(
        description=(
            "Texts to anonymize. At most ML_MAX_BATCH_SIZE items per request "
            "(default 100), otherwise 413 BATCH_TOO_LARGE."
        )
    )


class AnonymizeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[AnonymizeItem]
