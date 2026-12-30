"""Input and output of the anonymization use cases."""

from dataclasses import dataclass

from aura_core.anonymization.domain.entities import AnonymizedItem, TextToAnonymize


@dataclass(frozen=True, slots=True)
class AnonymizeTextsInput:
    items: tuple[TextToAnonymize, ...]


@dataclass(frozen=True, slots=True)
class AnonymizeTextsOutput:
    items: tuple[AnonymizedItem, ...]
