import pytest

from aura_serving.main.config import InvalidSettingsError, load_settings


def test_uses_default_batch_size_when_variable_is_missing() -> None:
    assert load_settings({}).max_batch_size == 100


@pytest.mark.parametrize("raw", ["1", "100", "1000"])
def test_reads_batch_size_inside_range(raw: str) -> None:
    assert load_settings({"ML_MAX_BATCH_SIZE": raw}).max_batch_size == int(raw)


@pytest.mark.parametrize("raw", ["0", "1001", "-5", "abc", ""])
def test_rejects_batch_size_outside_range_without_echoing_value(raw: str) -> None:
    with pytest.raises(InvalidSettingsError) as error:
        load_settings({"ML_MAX_BATCH_SIZE": raw})

    assert "max_batch_size" in str(error.value)
    assert raw not in str(error.value) or raw == ""
