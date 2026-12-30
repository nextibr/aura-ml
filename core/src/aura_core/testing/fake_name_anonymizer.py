"""Test double for the `NameAnonymizer` port."""

from collections.abc import Sequence

from aura_core.anonymization.domain.entities import AnonymizedText


class FakeNameAnonymizer:
    """Returns each text unchanged, wrapped as `AnonymizedText`."""

    def anonymize_names(self, texts: Sequence[str]) -> list[AnonymizedText]:
        return [AnonymizedText(text) for text in texts]
