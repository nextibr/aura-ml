"""Pure rules of the anonymization module: person-name detection and masking.

Rules (DD-09):
1. A capitalized token found in the first-name gazetteer is a name.
2. After a trigger ("meu nome é", "me chamo", "sou a/o", ...), 1 to 3 capitalized
   words are names. After weak triggers ("oi", "obrigada", ...), the first word
   must also be in the gazetteer.
3. A capitalized surname right after an already detected first name is a name.

Stage 1 tokens ("[email]", "[link]", ...) and "[nome]" are never altered.
Texts are never logged and never included in exceptions.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from aura_core.anonymization.domain.entities import NameSpan

NAME_TOKEN = "[nome]"
DEFAULT_MAX_BATCH_SIZE = 100
MAX_TEXT_LENGTH = 2000

MAX_NAME_WORDS = 3

# Beauty terms that look like names but are not (casefolded).
NON_NAME_TERMS: frozenset[str] = frozenset(
    {
        "rosa",
        "nude",
        "marrom",
        "coral",
        "pêssego",
        "pessego",
        "vinho",
        "vermelho",
        "cereja",
        "bege",
        "lilás",
        "lilas",
        "violeta",
        "terracota",
        "dourado",
        "prata",
        "bronze",
        "cobre",
        "caramelo",
        "chocolate",
        "creme",
        "champagne",
        "marfim",
        "grafite",
        "areia",
        "mel",
        "preto",
        "branco",
        "azul",
        "verde",
        "amarelo",
        "laranja",
        "cinza",
        "roxo",
        "pérola",
        "perola",
        "oliva",
        "malva",
        "fúcsia",
        "fucsia",
        "magenta",
        "berinjela",
        "ameixa",
        "framboesa",
        "morango",
    }
)

_WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")
_PROTECTED = re.compile(r"\[[^\]\s]{1,20}\]")
_STRONG_TRIGGER = re.compile(
    r"(?<!\w)(?:meu\s+nome\s+[eé]|me\s+chamo|sou\s+[ao]|aqui\s+[eé]\s+[ao]|falei\s+com\s+[ao])\s+",
    re.IGNORECASE,
)
_WEAK_TRIGGER = re.compile(
    r"(?<!\w)(?:oi|olá|ola|obrigada|obrigado|valeu)(?:\s*,)?\s+",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class _Word:
    start: int
    end: int
    folded: str
    is_capitalized: bool
    follows_space: bool  # separated from the previous word only by whitespace


def _split_words(text: str) -> list[_Word]:
    protected = [(m.start(), m.end()) for m in _PROTECTED.finditer(text)]
    words: list[_Word] = []
    previous_end: int | None = None
    for match in _WORD.finditer(text):
        if any(start <= match.start() < end for start, end in protected):
            previous_end = None
            continue
        follows_space = previous_end is not None and text[previous_end : match.start()].isspace()
        words.append(
            _Word(
                start=match.start(),
                end=match.end(),
                folded=match.group().casefold(),
                is_capitalized=match.group()[0].isupper(),
                follows_space=follows_space,
            )
        )
        previous_end = match.end()
    return words


def _flag_gazetteer_names(
    words: list[_Word], first_names: frozenset[str], flagged: list[bool]
) -> None:
    for i, word in enumerate(words):
        if word.is_capitalized and word.folded in first_names and word.folded not in NON_NAME_TERMS:
            flagged[i] = True


def _flag_trigger_names(
    text: str,
    words: list[_Word],
    first_names: frozenset[str],
    flagged: list[bool],
) -> None:
    index_by_start = {word.start: i for i, word in enumerate(words)}
    for match in _STRONG_TRIGGER.finditer(text):
        i = index_by_start.get(match.end())
        taken = 0
        while i is not None and i < len(words) and taken < MAX_NAME_WORDS:
            word = words[i]
            if not word.is_capitalized or (taken > 0 and not word.follows_space):
                break
            flagged[i] = True
            taken += 1
            i += 1
    for match in _WEAK_TRIGGER.finditer(text):
        i = index_by_start.get(match.end())
        if i is not None and words[i].is_capitalized and words[i].folded in first_names:
            flagged[i] = True


def _flag_surnames(words: list[_Word], flagged: list[bool]) -> None:
    run_length = 0
    for i, word in enumerate(words):
        continues_run = i > 0 and flagged[i - 1] and word.follows_space
        if flagged[i]:
            run_length = run_length + 1 if continues_run else 1
        elif (
            continues_run
            and run_length < MAX_NAME_WORDS
            and word.is_capitalized
            and word.folded not in NON_NAME_TERMS
        ):
            flagged[i] = True
            run_length += 1
        else:
            run_length = 0


def find_name_spans(text: str, first_names: frozenset[str]) -> list[NameSpan]:
    """Return sorted, non-overlapping spans of person names found in ``text``.

    ``first_names`` must hold casefolded first names.
    """
    words = _split_words(text)
    flagged = [False] * len(words)
    _flag_gazetteer_names(words, first_names, flagged)
    _flag_trigger_names(text, words, first_names, flagged)
    _flag_surnames(words, flagged)

    spans: list[NameSpan] = []
    for i, word in enumerate(words):
        if not flagged[i]:
            continue
        if i > 0 and flagged[i - 1] and word.follows_space:
            spans[-1] = NameSpan(start=spans[-1].start, end=word.end)
        else:
            spans.append(NameSpan(start=word.start, end=word.end))
    return spans


def replace_spans(text: str, spans: Sequence[NameSpan]) -> str:
    """Replace each span with ``NAME_TOKEN``. Spans must be sorted and disjoint."""
    parts: list[str] = []
    cursor = 0
    for span in spans:
        if span.start < cursor or span.end <= span.start or span.end > len(text):
            raise ValueError("invalid name spans")
        parts.append(text[cursor : span.start])
        parts.append(NAME_TOKEN)
        cursor = span.end
    parts.append(text[cursor:])
    return "".join(parts)
