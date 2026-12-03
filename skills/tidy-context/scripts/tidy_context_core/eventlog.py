"""Append-only JSON-lines event log with simple size rotation. Never raises, never logs message content."""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from pathlib import Path
from typing import Optional

from .version import __version__

_LOG = logging.getLogger("tidy_context")
_LOCK = threading.Lock()
MAX_BYTES = 1_000_000


def log_event(path: Optional[Path], event: str, **fields) -> None:
    """Write one JSON line. A failing log never affects the conversation."""
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "v": __version__, "event": event}
    record.update({k: v for k, v in fields.items() if v is not None})
    line = json.dumps(record, ensure_ascii=False, default=str)
    _LOG.info("%s", line)
    if path is None:
        return
    try:
        with _LOCK:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists() and path.stat().st_size > MAX_BYTES:
                os.replace(path, path.with_name(path.name + ".1"))
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
    except Exception as exc:
        _LOG.warning("tidy-context: cannot write log file %s: %s", path, exc)
