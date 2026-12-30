"""Composition root: holds the instances the app needs. Nothing is loaded at import time."""

from dataclasses import dataclass

from aura_core.anonymization.application.anonymize_texts_use_case import AnonymizeTextsUseCase
from aura_core.anonymization.domain.errors import AnonymizerNotReadyError
from aura_core.anonymization.domain.ports import NameAnonymizer
from aura_serving.anonymization.infrastructure.rule_based_name_anonymizer import (
    RuleBasedNameAnonymizer,
    load_first_names,
)
from aura_serving.main.config import Settings, load_settings

ANONYMIZER_MODEL_VERSION = "anonymizer-rules-v1"


@dataclass(frozen=True, slots=True)
class Container:
    settings: Settings
    model_version: str
    # None means the anonymizer did not load, so the service fails closed (503).
    name_anonymizer: NameAnonymizer | None

    @property
    def is_anonymizer_ready(self) -> bool:
        return self.name_anonymizer is not None

    def get_anonymize_texts_use_case(self) -> AnonymizeTextsUseCase | None:
        if self.name_anonymizer is None:
            return None
        return AnonymizeTextsUseCase(self.name_anonymizer, self.settings.max_batch_size)


def _load_name_anonymizer() -> NameAnonymizer | None:
    try:
        return RuleBasedNameAnonymizer(load_first_names())
    except AnonymizerNotReadyError:
        # The app still boots: routes answer 503 and `/health` stays reachable.
        return None


def build_container(settings: Settings | None = None) -> Container:
    return Container(
        settings=load_settings() if settings is None else settings,
        model_version=ANONYMIZER_MODEL_VERSION,
        name_anonymizer=_load_name_anonymizer(),
    )
