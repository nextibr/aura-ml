from collections.abc import Sequence

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from aura_core.anonymization.application.anonymize_texts_use_case import AnonymizeTextsUseCase
from aura_core.anonymization.application.dto import AnonymizeTextsInput
from aura_core.anonymization.domain.entities import AnonymizedText, RecordId, TextToAnonymize
from aura_core.anonymization.domain.rules import MAX_TEXT_LENGTH
from aura_core.shared.kernel.result import Ok


class ReversingNameAnonymizer:
    """Deterministic fake: output i is the reversed input i, so position is observable."""

    def anonymize_names(self, texts: Sequence[str]) -> list[AnonymizedText]:
        return [AnonymizedText(text[::-1]) for text in texts]


_record_ids = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789-_", min_size=1, max_size=12)
_texts = st.text(min_size=1, max_size=MAX_TEXT_LENGTH)


@st.composite
def _valid_batches(draw: st.DrawFn) -> tuple[int, tuple[TextToAnonymize, ...]]:
    max_batch_size = draw(st.integers(min_value=1, max_value=30))
    ids = draw(st.lists(_record_ids, min_size=1, max_size=max_batch_size, unique=True))
    texts = draw(st.lists(_texts, min_size=len(ids), max_size=len(ids)))
    items = tuple(
        TextToAnonymize(record_id=RecordId(record_id), text=text)
        for record_id, text in zip(ids, texts, strict=True)
    )
    return max_batch_size, items


# Feature: ingestion-module, Property 9: ML batch preserves order and record_id
# **Validates: Requirements 9.1**
@settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(batch=_valid_batches())
def test_property_9_batch_preserves_order_and_record_ids(
    batch: tuple[int, tuple[TextToAnonymize, ...]],
) -> None:
    max_batch_size, items = batch
    use_case = AnonymizeTextsUseCase(ReversingNameAnonymizer(), max_batch_size)

    result = use_case.execute(AnonymizeTextsInput(items))

    assert isinstance(result, Ok)
    output = result.value.items
    assert len(output) == len(items)
    assert [o.record_id for o in output] == [i.record_id for i in items]
    assert [o.text for o in output] == [i.text[::-1] for i in items]
