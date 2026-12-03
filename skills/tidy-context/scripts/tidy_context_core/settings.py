"""Settings: one flat, validated structure. Every value falls back to its default, so a typo in a config
file can never break a turn. ``Settings.load(get)`` takes any ``get(key, default)`` callable (Hermes passes
``ctx.get_config``; the CLI passes a JSON file)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, List, Mapping, Optional

from . import texts

MODES = ("off", "log", "offer")

# The history estimate (about 4 characters per token) misses the system prompt, the tool schemas and the
# skill index. Measured once in a real Hermes session: estimate 122,943 against a real prompt of
# about 166,500; fresh sessions start at 42,000-45,000 prompt tokens.
DEFAULT_ESTIMATE_OVERHEAD = 40_000
# Used when neither an explicit limit nor the host's compaction point is known (CLI, other tools).
DEFAULT_FALLBACK_THRESHOLD = 120_000


def _as_bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("true", "yes", "1", "on"):
            return True
        if low in ("false", "no", "0", "off"):
            return False
    return default


def _as_int(value: Any, default: Optional[int], minimum: int = 0) -> Optional[int]:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return number if number >= minimum else default


def _as_float(value: Any, default: float, low: float, high: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if low <= number <= high else default


def _as_str_list(value: Any, default: List[str]) -> List[str]:
    if isinstance(value, str):
        value = [part.strip() for part in value.split(",")]
    if isinstance(value, (list, tuple)):
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        return cleaned or list(default)
    return list(default)


@dataclass(frozen=True)
class Settings:
    mode: str = "offer"  # off | log (record only) | offer (offer in chat, always as a question)
    language: str = "en"
    threshold_tokens: Optional[int] = None
    threshold_fraction: float = 0.6  # share of the host's compaction point, when it is known
    fallback_threshold_tokens: int = DEFAULT_FALLBACK_THRESHOLD
    threshold_messages: int = 90  # second criterion; 0 switches it off
    max_offers_per_chain: int = 2
    surfaces: List[str] = field(default_factory=list)  # allow-list; empty = every human surface
    disabled_surfaces: List[str] = field(default_factory=list)
    handover_dir: Optional[Path] = None
    required_sections: List[str] = field(default_factory=list)
    question: str = ""
    estimate_overhead_tokens: int = DEFAULT_ESTIMATE_OVERHEAD
    instruction: str = ""
    instruction_file: Optional[Path] = None
    max_file_bytes: int = 500_000
    min_file_chars: int = 200
    extra_secret_patterns: List[str] = field(default_factory=list)
    log_file: Optional[Path] = None
    log_measurements: bool = False

    @property
    def offers(self) -> bool:
        return self.mode == "offer"

    @classmethod
    def from_mapping(cls, data: Optional[Mapping[str, Any]]) -> "Settings":
        data = dict(data or {})
        return cls.load(lambda key, default=None: data.get(key, default))

    @classmethod
    def load(cls, get_raw: Callable[..., Any]) -> "Settings":
        """Build Settings from a ``get(key, default)`` callable. Never raises."""

        def get(key: str, default: Any = None) -> Any:
            try:
                value = get_raw(key, default)
            except Exception:
                return default
            return default if value is None else value

        language = str(get("language", "en")).strip().lower()
        if language not in texts.LANGUAGES:
            language = "en"
        lang = texts.pack(language)

        mode = str(get("mode", "offer")).strip().lower()
        if mode not in MODES:
            mode = "offer"

        def opt_path(key: str) -> Optional[Path]:
            raw = get(key, None)
            return Path(str(raw)).expanduser() if raw not in (None, "") else None

        def lowered(key: str) -> List[str]:
            raw = get(key, [])
            return [p.lower() for p in _as_str_list(raw, [])] if raw else []

        return cls(
            mode=mode,
            language=language,
            threshold_tokens=_as_int(get("threshold_tokens", None), None, 1000),
            threshold_fraction=_as_float(get("threshold_fraction", 0.6), 0.6, 0.05, 1.0),
            fallback_threshold_tokens=int(_as_int(
                get("fallback_threshold_tokens", DEFAULT_FALLBACK_THRESHOLD), DEFAULT_FALLBACK_THRESHOLD, 1000
            ) or DEFAULT_FALLBACK_THRESHOLD),
            threshold_messages=_as_int(get("threshold_messages", 90), 90, 0) or 0,
            max_offers_per_chain=_as_int(get("max_offers_per_chain", 2), 2, 1) or 2,
            surfaces=lowered("surfaces"),
            disabled_surfaces=lowered("disabled_surfaces"),
            handover_dir=opt_path("handover_dir"),
            required_sections=_as_str_list(get("required_sections", None), lang["required_sections"]),
            question=str(get("question", "") or "").strip(),
            estimate_overhead_tokens=int(_as_int(
                get("estimate_overhead_tokens", DEFAULT_ESTIMATE_OVERHEAD), DEFAULT_ESTIMATE_OVERHEAD, 0
            ) or 0),
            instruction=str(get("instruction", "") or ""),
            instruction_file=opt_path("instruction_file"),
            max_file_bytes=_as_int(get("max_file_bytes", 500_000), 500_000, 1000) or 500_000,
            min_file_chars=_as_int(get("min_file_chars", 200), 200, 0) or 0,
            extra_secret_patterns=_as_str_list(get("secret_patterns", []), []) if get("secret_patterns", []) else [],
            log_file=opt_path("log_file"),
            log_measurements=_as_bool(get("log_measurements", False), False),
        )
