"""Check a handover file: location, size, required headings, credentials. Pure functions, no host code."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import secrets_scan
from .settings import Settings

_UMLAUTS = str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "ss"})


def fold_text(value: str) -> str:
    """Case and umlaut tolerant form for heading comparison: 'Nächste' == 'Naechste' == 'naechste'.

    Models often write ASCII (ae/oe/ue) even when the configured heading has an umlaut. Both sides are
    folded the same way, so the comparison stays consistent. Newlines are kept (headings are per line).
    """
    text = unicodedata.normalize("NFC", str(value)).casefold().translate(_UMLAUTS)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"ae|oe|ue", lambda m: m.group(0)[0], text)


def missing_sections(text: str, sections: List[str]) -> List[str]:
    folded = fold_text(text)
    return [
        section for section in sections
        if not re.search(r"(?im)^#{1,6}\s+.*" + re.escape(fold_text(section)), folded)
    ]


def check_file(settings: Settings, raw_path: Any, base_dir: Path) -> Dict[str, Any]:
    """Validate the handover file. Returns ``{"ok": True, "path": ...}`` or ``{"ok": False, "error": ...}``.
    The file must be a .md file inside ``base_dir`` (so a tool call can never be pointed at other files)."""

    def fail(message: str, **extra: Any) -> Dict[str, Any]:
        return {"ok": False, "error": message, **extra}

    if not raw_path or not str(raw_path).strip():
        return fail("file_path is empty.")
    base = Path(base_dir).expanduser()
    try:
        base_resolved = base.resolve()
        candidate = Path(str(raw_path).strip()).expanduser()
        if not candidate.is_absolute():
            candidate = base / candidate
        resolved = candidate.resolve()
        resolved.relative_to(base_resolved)
    except ValueError:
        return fail(f"File is outside the allowed handover directory {base}.")
    except OSError as exc:
        return fail(f"Cannot resolve file path: {exc}")
    if resolved.suffix.lower() != ".md":
        return fail("Handover file must be a .md file.")
    if not resolved.is_file():
        return fail(f"File does not exist: {resolved}")
    size = resolved.stat().st_size
    if size > settings.max_file_bytes:
        return fail(f"File is too large ({size} bytes, limit {settings.max_file_bytes}).")
    text = resolved.read_text(encoding="utf-8", errors="replace")
    if len(text.strip()) < settings.min_file_chars:
        return fail(f"File is too short (minimum {settings.min_file_chars} characters).")
    missing = missing_sections(text, settings.required_sections)
    if missing:
        return fail(
            "Missing required headings: " + ", ".join(missing) + ". "
            "The file needs one markdown heading line (for example '## " + missing[0] + "') for each of: "
            + ", ".join(settings.required_sections) + " (case does not matter; ae/oe/ue for umlauts is accepted).",
            missing=missing,
        )
    hits = secrets_scan.scan(text, settings.extra_secret_patterns)
    if hits:
        summary = sorted({f"{name} (line {line})" for name, line in hits})[:10]
        return fail("File looks like it contains credentials: " + "; ".join(summary)
                    + ". Remove them and check again.", hits=[h[0] for h in hits])
    return {"ok": True, "path": str(resolved), "bytes": size, "chars": len(text), "sections": settings.required_sections}


def check_text_for_secrets(settings: Settings, *parts: Optional[str]) -> List[str]:
    """Pattern names found in free text (topic, summary); values are never returned."""
    hits = secrets_scan.scan("\n".join(p or "" for p in parts), settings.extra_secret_patterns)
    return sorted({name for name, _ in hits})
