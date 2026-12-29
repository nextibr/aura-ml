"""HTTP schemas of `POST /v1/anonymize` (snake_case JSON).

Text length and emptiness are not checked here: the use case rejects them with
`INVALID_REQUEST`, so the code stays stable and no text reaches an error body.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

RecordIdField = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9._-]{1,64}$")]


class AnonymizeItem(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    record_id: RecordIdField
    text: str


class AnonymizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[AnonymizeItem]


class AnonymizeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[AnonymizeItem]
