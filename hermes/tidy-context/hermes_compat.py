"""The only module that knows how Hermes is wired. Every Hermes import is optional and has a fallback, so a
Hermes update that moves a helper degrades one feature instead of breaking the plugin.

Used only through documented seams: ``hermes_constants.get_hermes_home`` and
``gateway.session_context.get_session_env`` (both on the public plugin API list), and the read-only config
reader. If the config reader is missing, the host's compaction point is unknown and the fixed fallback
threshold applies.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable, Optional

MIN_HERMES = "0.21.6"  # the hook set (pre_llm_call, post_api_request, post_compaction) exists from here on


def session_env(name: str, default: str = "") -> str:
    try:
        from gateway.session_context import get_session_env
    except Exception:
        return os.environ.get(name, default)
    try:
        return get_session_env(name, default)
    except Exception:
        return default


def hermes_home() -> Path:
    try:
        from hermes_constants import get_hermes_home
        return Path(get_hermes_home())
    except Exception:
        return Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))


def read_config() -> dict:
    """The host's config.yaml, read-only; {} when it cannot be read."""
    try:
        from hermes_cli.config import load_config_readonly
        return load_config_readonly() or {}
    except Exception:
        return {}


def data_dir() -> Path:
    """Profile-scoped data directory of the plugin (log file, default handover directory)."""
    return hermes_home() / "plugin-data" / "tidy-context"


def call_if_present(obj: Any, method: str, default: Any = None) -> Any:
    """``obj.method()`` if the context offers it, else ``default`` (older Hermes versions lack some helpers)."""
    func: Optional[Callable[[], Any]] = getattr(obj, method, None)
    if func is None:
        return default
    try:
        return func()
    except Exception:
        return default
