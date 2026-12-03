"""Where things live, and a tiny atomic JSON-file store for the per-session state.

Standalone default: ``$TIDY_CONTEXT_HOME`` or ``~/.tidy-context``. Adapters pass their own directories.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any, Optional


def default_home() -> Path:
    raw = os.environ.get("TIDY_CONTEXT_HOME")
    return Path(raw).expanduser() if raw else Path.home() / ".tidy-context"


def default_handover_dir(home: Optional[Path] = None) -> Path:
    return (home or default_home()) / "handovers"


class JsonFileBackend:
    """``get(key, default)`` / ``set(key, value)`` on one JSON file; writes are atomic (temp file, rename)."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()

    def _read(self) -> dict:
        try:
            with open(self.path, encoding="utf-8") as handle:
                data = json.load(handle)
            return data if isinstance(data, dict) else {}
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):
            return {}  # a damaged state file only costs one extra offer

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            return self._read().get(key, default)

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            data = self._read()
            data[key] = value
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=self.path.name + ".", dir=str(self.path.parent))
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(data, handle, ensure_ascii=False)
                os.replace(tmp, self.path)
            except BaseException:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise


def latest_handover(directory: Path) -> Optional[Path]:
    """Newest ``*.md`` file in the handover directory (by modification time), or None."""
    try:
        files = [p for p in Path(directory).expanduser().glob("*.md") if p.is_file()]
    except OSError:
        return None
    return max(files, key=lambda p: p.stat().st_mtime) if files else None
