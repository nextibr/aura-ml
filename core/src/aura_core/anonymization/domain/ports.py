"""Ports of the anonymization module."""

from collections.abc import Sequence
from typing import Protocol

from aura_core.anonymization.domain.entities import AnonymizedText


class NameAnonymizer(Protocol):
    """Removes person names from texts. Returns one result per input, in order."""

    def anonymize_names(self, texts: Sequence[str]) -> list[AnonymizedText]: ...
