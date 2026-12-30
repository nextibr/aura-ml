"""Loads a gazetteer (one entry per line) from a packaged text resource.

Called at startup by the container, never at import time. Error messages name the
resource only, never its content.
"""

from importlib.resources.abc import Traversable

from aura_core.anonymization.domain.errors import AnonymizerNotReadyError

COMMENT_PREFIX = "#"


def load_gazetteer(source: Traversable, *, resource_name: str) -> frozenset[str]:
    """Read UTF-8 lines, skip blanks and ``#`` comments, return casefolded entries."""
    try:
        raw = source.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise AnonymizerNotReadyError(f"gazetteer resource unreadable: {resource_name}") from exc
    entries = frozenset(
        line.strip().casefold()
        for line in raw.splitlines()
        if line.strip() and not line.lstrip().startswith(COMMENT_PREFIX)
    )
    if not entries:
        raise AnonymizerNotReadyError(f"gazetteer resource is empty: {resource_name}")
    return entries
