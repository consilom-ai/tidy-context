"""Language packs (texts/de.json, texts/en.json) and a forgiving template renderer."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Mapping

LANGUAGES = ("en", "de")
_DIR = Path(__file__).resolve().parent / "texts"


@lru_cache(maxsize=None)
def _load(language: str) -> Dict[str, Any]:
    with open(_DIR / f"{language}.json", encoding="utf-8") as handle:
        return json.load(handle)


def pack(language: str) -> Dict[str, Any]:
    """The text pack for ``language`` (falls back to English)."""
    language = str(language or "en").strip().lower()
    return _load(language if language in LANGUAGES else "en")


class _Safe(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def render(template: str, values: Mapping[str, Any]) -> str:
    """str.format with unknown placeholders left untouched (a typo never raises)."""
    try:
        return str(template).format_map(_Safe(values))
    except Exception:
        return str(template)
