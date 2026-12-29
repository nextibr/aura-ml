"""Entities and value types of the anonymization module."""

from dataclasses import dataclass
from typing import NewType

RecordId = NewType("RecordId", str)
AnonymizedText = NewType("AnonymizedText", str)


@dataclass(frozen=True, slots=True)
class TextToAnonymize:
    """A text already masked by stage 1 (PII), identified by its source record."""

    record_id: RecordId
    text: str


@dataclass(frozen=True, slots=True)
class AnonymizedItem:
    record_id: RecordId
    text: AnonymizedText


@dataclass(frozen=True, slots=True)
class NameSpan:
    """Half-open character range [start, end) of a person name in a text."""

    start: int
    end: int
