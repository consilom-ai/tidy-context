"""Measure the fill level of a conversation from real token counts (never from characters, when avoidable).

Two sources: the ``usage`` block an API response carries (any host), and the transcript file of Claude
Code (JSON lines, ``message.usage``). The sum of fresh input, cache reads and cache writes is the prompt
size the model actually saw; that is the number that grows with every turn.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

_TAIL_BYTES = 4 * 1024 * 1024  # a transcript can be large; the last assistant entry is near the end


@dataclass
class Measurement:
    tokens: int
    output_tokens: int = 0
    source: str = ""
    model: str = ""
    session_id: str = ""
    file: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v not in ("", None)}


def estimate_tokens(value: Any) -> int:
    """Rough fallback (about 4 characters per token). Only used when no real measurement exists yet."""
    try:
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    except Exception:
        text = str(value)
    return len(text) // 4


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def prompt_tokens_from_usage(usage: Any) -> Optional[int]:
    """Prompt size from a usage dict. Understands the Hermes keys (``prompt_tokens`` or ``input_tokens`` +
    ``cache_read_tokens`` + ``cache_write_tokens``) and the Anthropic keys (``input_tokens`` +
    ``cache_read_input_tokens`` + ``cache_creation_input_tokens``). None if nothing usable is in it."""
    if not isinstance(usage, dict):
        return None
    if usage.get("prompt_tokens"):
        return _int(usage["prompt_tokens"])
    total = (
        _int(usage.get("input_tokens"))
        + _int(usage.get("cache_read_tokens")) + _int(usage.get("cache_write_tokens"))
        + _int(usage.get("cache_read_input_tokens")) + _int(usage.get("cache_creation_input_tokens"))
    )
    return total or None


def _lines_from_end(path: Path) -> Iterator[str]:
    """Lines of a text file, last first, reading at most the tail first and the whole file only if needed."""
    size = path.stat().st_size
    for window in (_TAIL_BYTES, size):
        with open(path, "rb") as handle:
            start = max(0, size - window)
            handle.seek(start)
            chunk = handle.read()
        lines = chunk.decode("utf-8", errors="replace").splitlines()
        if start > 0 and lines:
            lines = lines[1:]  # the first line of a tail window may be cut
        yield from reversed(lines)
        if start == 0:
            return
        # The generator is only resumed when the tail held no usable entry; the second pass then reads
        # the whole file (the tail lines are seen again, which is harmless).


def measure_transcript(path: os.PathLike) -> Optional[Measurement]:
    """Fill level from a Claude Code transcript: the last assistant entry (main chain, not a sub-agent)
    that carries a usage block. None if the file has none."""
    file = Path(path).expanduser()
    for line in _lines_from_end(file):
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict) or entry.get("isSidechain"):
            continue
        message = entry.get("message")
        if not isinstance(message, dict) or message.get("role") not in (None, "assistant"):
            continue
        tokens = prompt_tokens_from_usage(message.get("usage"))
        if tokens:
            return Measurement(
                tokens=tokens,
                output_tokens=_int((message.get("usage") or {}).get("output_tokens")),
                source="transcript",
                model=str(message.get("model") or ""),
                session_id=str(entry.get("sessionId") or ""),
                file=str(file),
            )
    return None
