"""Composition root: holds the instances the app needs. Nothing is loaded at import time."""

from dataclasses import dataclass

from aura_core.anonymization.domain.ports import NameAnonymizer
from aura_serving.main.config import Settings, load_settings

ANONYMIZER_MODEL_VERSION = "anonymizer-rules-v1"


@dataclass(frozen=True, slots=True)
class Container:
    settings: Settings
    model_version: str
    # None means the anonymizer did not load, so `/health` answers 503.
    name_anonymizer: NameAnonymizer | None

    @property
    def is_anonymizer_ready(self) -> bool:
        return self.name_anonymizer is not None


def build_container(settings: Settings | None = None) -> Container:
    # The rule based anonymizer and its gazetteer are wired here by a later task.
    return Container(
        settings=load_settings() if settings is None else settings,
        model_version=ANONYMIZER_MODEL_VERSION,
        name_anonymizer=None,
    )
