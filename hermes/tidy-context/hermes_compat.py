"""The only module that knows how Hermes is wired. Every Hermes import is optional and has a fallback, so a
Hermes update that moves a helper degrades one feature instead of breaking the plugin.

Used only through documented seams: ``hermes_constants.get_hermes_home``,
``gateway.session_context.get_session_env`` and ``plugins.plugin_storage.plugin_data_dir`` (checked against
the public plugin API list of Hermes main, 03.12.2026), and the read-only config
reader. If the config reader is missing, the host's compaction point is unknown and the fixed fallback
threshold applies.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable, Optional

MIN_HERMES = "0.22.3"  # post_compaction is a known hook from v0.22.3 on (absent in v0.22.2 and v0.21.6, checked 03.12.2026)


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


PLUGIN_NAME = "tidy-context"


def data_dir() -> Path:
    """Profile-scoped data directory of the plugin (log file, default handover directory).

    Hermes' helper ``plugins.plugin_storage.plugin_data_dir`` returns the same path,
    ``<HERMES_HOME>/plugin-data/tidy-context`` (source identical in v0.21.6 and v0.22.3, read 03.12.2026), creates it
    and follows the active profile. Current Hermes main also raises ``FileNotFoundError`` when the profile was
    deleted while a session was still bound to it. That error is passed on on purpose, so the plugin does not
    recreate the profile's folder; the hooks catch it (``adapter.log`` and the hook wrappers). Without the helper
    (standalone use, other hosts) the same path is built by hand.
    """
    try:
        from plugins.plugin_storage import plugin_data_dir
    except Exception:
        return hermes_home() / "plugin-data" / PLUGIN_NAME
    return Path(plugin_data_dir(PLUGIN_NAME))


def call_if_present(obj: Any, method: str, default: Any = None) -> Any:
    """``obj.method()`` if the context offers it, else ``default`` (older Hermes versions lack some helpers)."""
    func: Optional[Callable[[], Any]] = getattr(obj, method, None)
    if func is None:
        return default
    try:
        return func()
    except Exception:
        return default
