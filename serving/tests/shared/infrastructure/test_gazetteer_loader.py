import builtins
import importlib
import sys
from pathlib import Path

import pytest

from aura_core.anonymization.domain.errors import AnonymizerNotReadyError
from aura_serving.anonymization.infrastructure.rule_based_name_anonymizer import (
    load_first_names,
)
from aura_serving.shared.infrastructure.gazetteer_loader import load_gazetteer

MIN_REAL_GAZETTEER_SIZE = 4000


def test_loads_entries_skipping_blanks_and_comments(tmp_path: Path) -> None:
    path = tmp_path / "names.txt"
    path.write_text("# comment\n\nAna\n  Maria  \nJosé\n", encoding="utf-8")
    assert load_gazetteer(path, resource_name="names.txt") == frozenset({"ana", "maria", "josé"})


def test_missing_file_raises_not_ready(tmp_path: Path) -> None:
    with pytest.raises(AnonymizerNotReadyError, match="names.txt"):
        load_gazetteer(tmp_path / "names.txt", resource_name="names.txt")


def test_empty_file_raises_not_ready(tmp_path: Path) -> None:
    path = tmp_path / "names.txt"
    path.write_text("# only a comment\n\n", encoding="utf-8")
    with pytest.raises(AnonymizerNotReadyError):
        load_gazetteer(path, resource_name="names.txt")


def test_invalid_utf8_raises_not_ready_without_content(tmp_path: Path) -> None:
    path = tmp_path / "names.txt"
    path.write_bytes(b"\xff\xfe\xfa")
    with pytest.raises(AnonymizerNotReadyError) as info:
        load_gazetteer(path, resource_name="names.txt")
    assert "xff" not in str(info.value)


def test_real_gazetteer_has_minimum_size_and_corpus_names() -> None:
    names = load_first_names()
    assert len(names) >= MIN_REAL_GAZETTEER_SIZE
    assert {"camila", "thiago", "vitória", "patrícia"} <= names
    assert not {"rosa", "nude", "coral", "marrom"} & names


def test_import_does_not_open_files(monkeypatch: pytest.MonkeyPatch) -> None:
    module_name = "aura_serving.anonymization.infrastructure.rule_based_name_anonymizer"
    loader_name = "aura_serving.shared.infrastructure.gazetteer_loader"
    for name in (module_name, loader_name):
        sys.modules.pop(name, None)
    opened: list[object] = []
    real_open = builtins.open
    real_read_text = Path.read_text

    def spy_open(*args: object, **kwargs: object) -> object:
        opened.append(args[0] if args else None)
        return real_open(*args, **kwargs)  # type: ignore[call-overload]

    def spy_read_text(self: Path, *args: object, **kwargs: object) -> str:
        opened.append(self)
        return real_read_text(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(builtins, "open", spy_open)
    monkeypatch.setattr(Path, "read_text", spy_read_text)
    importlib.import_module(module_name)
    assert not [p for p in opened if "names_pt_br" in str(p)]
