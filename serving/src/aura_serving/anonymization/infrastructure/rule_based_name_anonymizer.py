"""Rule based implementation of the `NameAnonymizer` port (DD-09)."""

from collections.abc import Sequence
from importlib import resources

from aura_core.anonymization.domain.entities import AnonymizedText
from aura_core.anonymization.domain.rules import find_name_spans, replace_spans
from aura_serving.shared.infrastructure.gazetteer_loader import load_gazetteer

FIRST_NAMES_RESOURCE = "names_pt_br.txt"


def load_first_names() -> frozenset[str]:
    """Load the packaged first-name gazetteer. Call at startup, not at import."""
    source = resources.files("aura_serving.anonymization.infrastructure") / FIRST_NAMES_RESOURCE
    return load_gazetteer(source, resource_name=FIRST_NAMES_RESOURCE)


class RuleBasedNameAnonymizer:
    """Replaces person names with ``[nome]`` using the gazetteer and trigger rules."""

    def __init__(self, first_names: frozenset[str]) -> None:
        self._first_names = first_names

    def anonymize_names(self, texts: Sequence[str]) -> list[AnonymizedText]:
        return [
            AnonymizedText(replace_spans(text, find_name_spans(text, self._first_names)))
            for text in texts
        ]
