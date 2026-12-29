import pytest
from hypothesis import given
from hypothesis import strategies as st

from aura_core.anonymization.domain.entities import NameSpan
from aura_core.anonymization.domain.rules import (
    NAME_TOKEN,
    find_name_spans,
    replace_spans,
)

FIRST_NAMES = frozenset(
    {
        "camila",
        "fernanda",
        "juliana",
        "rafael",
        "bianca",
        "mariana",
        "gustavo",
        "aline",
        "amanda",
        "priscila",
        "natália",
        "roberto",
        "renata",
        "paula",
        "rosa",
        "coral",
    }
)


def mask(text: str) -> str:
    return replace_spans(text, find_name_spans(text, FIRST_NAMES))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("meu nome é Camila e eu amei", "meu nome é [nome] e eu amei"),
        ("meu nome é Zelda Quux e comprei", "meu nome é [nome] e comprei"),
        ("me chamo Ana Bia Souza e adorei", "me chamo [nome] e adorei"),
        ("sou a Zelda e uso todo dia", "sou a [nome] e uso todo dia"),
        ("aqui é o Thor o frete chegou", "aqui é o [nome] o frete chegou"),
        ("falei com a Zelda ontem", "falei com a [nome] ontem"),
        ("MEU NOME É Carol e eu quero", "MEU NOME É [nome] e eu quero"),
        ("Oi gente, meu nome é Luana!", "Oi gente, meu nome é [nome]!"),
    ],
)
def test_masks_words_after_trigger(text: str, expected: str) -> None:
    assert mask(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("A Mariana disse que dura", "A [nome] disse que dura"),
        ("Valeu Gustavo pela dica", "Valeu [nome] pela dica"),
        ("Obrigada Aline, comprei hoje", "Obrigada [nome], comprei hoje"),
        ("Oi, Renata tudo bem", "Oi, [nome] tudo bem"),
        ("A Amanda e a Priscila compraram", "A [nome] e a [nome] compraram"),
        ("Obrigada Natália e Roberto", "Obrigada [nome] e [nome]"),
        ("A Renata 😂 jura que é igual", "A [nome] 😂 jura que é igual"),
    ],
)
def test_masks_capitalized_gazetteer_names(text: str, expected: str) -> None:
    assert mask(text) == expected


def test_masks_surname_after_masked_first_name() -> None:
    assert mask("A Fernanda Lima comprou") == "A [nome] comprou"


def test_lowercase_gazetteer_word_is_not_a_name() -> None:
    assert mask("a camila disse") == "a camila disse"


@pytest.mark.parametrize(
    "text",
    [
        "Amei o tom Rosa desse batom",
        "O Coral ficou lindo",
        "A cor Nude ficou perfeita",
        "Tem o Marrom em versão matte?",
        "O esmalte Vermelho Cereja secou",
        "Quero o gloss Pêssego e o Vinho",
        "Comprei o Lilás e o Violeta",
    ],
)
def test_beauty_terms_are_not_names(text: str) -> None:
    assert mask(text) == text


def test_surname_rule_does_not_swallow_beauty_term() -> None:
    assert mask("A Camila Rosa gostou") == "A [nome] Rosa gostou"
    assert mask("A Camila Nude gostou") == "A [nome] Nude gostou"


@pytest.mark.parametrize(
    "text",
    [
        "me chama no [telefone] que eu explico",
        "manda para [email] por favor",
        "segue [usuario] no perfil",
        "olha o produto em [link]",
        "meu cpf é [documento] para a nota",
        "Já falei com [nome] ontem",
    ],
)
def test_stage_one_and_name_tokens_are_untouched(text: str) -> None:
    assert mask(text) == text


def test_names_next_to_tokens_are_masked_and_tokens_kept() -> None:
    assert mask("A Camila mandou [email] para o suporte") == (
        "A [nome] mandou [email] para o suporte"
    )
    assert mask("[usuario] me indicou, sou a Zelda") == "[usuario] me indicou, sou a [nome]"


def test_texts_without_names_are_unchanged() -> None:
    for text in ("Chegou rápido e bem embalado", "", "😍😍 amei"):
        assert find_name_spans(text, FIRST_NAMES) == []
        assert mask(text) == text


def test_trigger_name_is_limited_to_three_words() -> None:
    assert mask("me chamo Ana Bia Clara Dora e adorei") == "me chamo [nome] Dora e adorei"


def test_spans_are_sorted_and_point_to_the_name() -> None:
    text = "A Amanda e a Priscila"
    spans = find_name_spans(text, FIRST_NAMES)
    assert [text[s.start : s.end] for s in spans] == ["Amanda", "Priscila"]


def test_replace_spans_rejects_invalid_spans_without_leaking_text() -> None:
    with pytest.raises(ValueError, match="invalid name spans") as info:
        replace_spans("secret text", [NameSpan(start=5, end=99)])
    assert "secret" not in str(info.value)


@given(st.text(max_size=200))
def test_masking_is_idempotent_and_never_raises(text: str) -> None:
    once = mask(text)
    assert mask(once) == once


@given(st.text(max_size=200))
def test_stage_one_tokens_survive_masking(text: str) -> None:
    source = f"{text} [email] [link] [documento] [telefone] [usuario] [nome]"
    result = mask(source)
    for token in ("[email]", "[link]", "[documento]", "[telefone]", "[usuario]", NAME_TOKEN):
        assert token in result
