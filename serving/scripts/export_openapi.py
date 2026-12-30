"""Exports the FastAPI OpenAPI document to `contracts/openapi.json`.

Usage: `uv run python serving/scripts/export_openapi.py [output_path]`

The app is built with default `Settings()` and no anonymizer, so nothing heavy loads and
the output never depends on environment variables. Importing this module runs nothing.
"""

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from aura_serving.main.config import Settings
from aura_serving.main.container import ANONYMIZER_MODEL_VERSION, Container
from aura_serving.main.create_app import create_app

DEFAULT_OUTPUT_PATH = Path(__file__).resolve().parents[2] / "contracts" / "openapi.json"


def build_openapi_document() -> dict[str, Any]:
    container = Container(
        settings=Settings(),
        model_version=ANONYMIZER_MODEL_VERSION,
        name_anonymizer=None,
    )
    return create_app(container).openapi()


def render_openapi(document: dict[str, Any]) -> str:
    return json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else list(argv)
    output_path = Path(arguments[0]) if arguments else DEFAULT_OUTPUT_PATH
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(render_openapi(build_openapi_document()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
