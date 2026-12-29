import pytest

from aura_serving.anonymization.infrastructure.rule_based_name_anonymizer import (
    RuleBasedNameAnonymizer,
    load_first_names,
)

# Subset of the shared corpus (contracts/anonymization-corpus). The full run is a later task.
PARTIAL_CASES = [
    ("meu nome é Camila e eu amei esse batom", "meu nome é [nome] e eu amei esse batom"),
    ("meu nome é Fernanda Lima e comprei o kit ontem", "meu nome é [nome] e comprei o kit ontem"),
    (
        "A Mariana disse que esse batom dura o dia todo",
        "A [nome] disse que esse batom dura o dia todo",
    ),
    ("Obrigada Aline, comprei hoje", "Obrigada [nome], comprei hoje"),
    ("Amei o tom Rosa desse batom", "Amei o tom Rosa desse batom"),
    ("A cor Nude ficou perfeita na minha pele", "A cor Nude ficou perfeita na minha pele"),
    ("A Amanda e a Priscila compraram o mesmo kit", "A [nome] e a [nome] compraram o mesmo kit"),
    ("A Helena mandou [email] para o suporte", "A [nome] mandou [email] para o suporte"),
    ("Chegou rápido e bem embalado", "Chegou rápido e bem embalado"),
]


@pytest.fixture(scope="module")
def anonymizer() -> RuleBasedNameAnonymizer:
    return RuleBasedNameAnonymizer(load_first_names())


@pytest.mark.parametrize(("text", "expected"), PARTIAL_CASES)
def test_partial_corpus_cases(
    anonymizer: RuleBasedNameAnonymizer, text: str, expected: str
) -> None:
    assert anonymizer.anonymize_names([text]) == [expected]


def test_preserves_order_and_length(anonymizer: RuleBasedNameAnonymizer) -> None:
    texts = ["sou a Juliana", "sem nome aqui", "Valeu Gustavo"]
    assert anonymizer.anonymize_names(texts) == ["sou a [nome]", "sem nome aqui", "Valeu [nome]"]


def test_uses_given_gazetteer() -> None:
    custom = RuleBasedNameAnonymizer(frozenset({"zelda"}))
    assert custom.anonymize_names(["A Zelda chegou", "A Camila chegou"]) == [
        "A [nome] chegou",
        "A Camila chegou",
    ]
