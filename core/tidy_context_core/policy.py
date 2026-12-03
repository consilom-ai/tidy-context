"""When to offer a handover: eligibility, thresholds, and the decision. No host code, no I/O except the tracker."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Mapping, Optional, Tuple

from .measure import estimate_tokens
from .settings import Settings
from .tracker import SessionState, Tracker

# Surfaces that are not a person typing into a chat. A handover is never offered there. Everything else
# (cli, tui, desktop and every messaging platform) counts as a human surface.
NON_HUMAN_SURFACES = frozenset({
    "", "acp", "api_server", "batch", "codex", "cron", "gateway", "kanban", "local", "msgraph_webhook",
    "subagent", "tool", "webhook",
})


def eligible(settings: Settings, surface: str) -> Optional[str]:
    """None if a human chat turn; otherwise the reason it is skipped."""
    surface = (surface or "").lower()
    if surface in NON_HUMAN_SURFACES:
        return f"non_human_surface:{surface or 'none'}"
    if settings.surfaces and surface not in settings.surfaces:
        return f"surface_not_enabled:{surface}"
    if surface in settings.disabled_surfaces:
        return f"surface_disabled:{surface}"
    return None


def compression_point(config: Optional[Mapping[str, Any]], context_length: Optional[int]) -> Optional[int]:
    """Where the host's own compaction starts, derived from a Hermes-style ``compression`` config section
    (approximation). None if unknown or switched off."""
    section = (config or {}).get("compression") if isinstance(config, Mapping) else None
    if not isinstance(section, Mapping):
        section = {}
    if section.get("enabled") is False:
        return None
    candidates: List[int] = []
    if context_length:
        try:
            ratio = float(section.get("threshold", 0.5))
        except (TypeError, ValueError):
            ratio = 0.5
        if int(context_length) < 512_000:
            ratio = max(ratio, 0.75)  # Hermes raises small-window thresholds to 0.75
        candidates.append(int(ratio * int(context_length)))
    cap = section.get("threshold_tokens")
    try:
        if cap:
            candidates.append(int(cap))
    except (TypeError, ValueError):
        pass
    return min(candidates) if candidates else None


def threshold_tokens(settings: Settings, compress_at: Optional[int]) -> Tuple[int, str]:
    """(limit, source): explicit setting, else a share of the host's compaction point, else the fallback."""
    if settings.threshold_tokens:
        return settings.threshold_tokens, "setting"
    if compress_at:
        return int(compress_at * settings.threshold_fraction), "compaction_point"
    return settings.fallback_threshold_tokens, "fallback"


def current_tokens(settings: Settings, state: SessionState, history: Any, user_message: str) -> Tuple[int, str]:
    """(tokens, source). A real measurement plus the new message when there is one, else an estimate that
    includes a flat allowance for the system prompt and tool schemas."""
    if state.token_source in ("usage", "transcript", "compaction") and state.tokens:
        return state.tokens + state.output_tokens + estimate_tokens(user_message or ""), state.token_source
    return estimate_tokens(history or []) + settings.estimate_overhead_tokens, "estimate"


@dataclass
class Decision:
    action: str  # "none" | "offer" | "would_offer" | "suppressed"
    reason: str = ""
    trigger: str = ""
    tokens: int = 0
    token_source: str = ""
    messages: int = 0
    limit_tokens: Optional[int] = None
    limit_source: str = ""
    compress_at: Optional[int] = None
    offers: int = 0

    def log_fields(self) -> dict:
        return {
            "trigger": self.trigger, "tokens": self.tokens, "token_source": self.token_source,
            "messages": self.messages, "threshold_tokens": self.limit_tokens,
            "threshold_source": self.limit_source, "compress_at": self.compress_at,
        }


def evaluate(
    settings: Settings,
    tracker: Tracker,
    session_id: str,
    *,
    surface: str,
    history: Any = None,
    user_message: str = "",
    compress_at: Optional[int] = None,
) -> Decision:
    """Decide whether this turn gets the offer. Records the offer in the tracker when it does."""
    if settings.mode == "off" or not session_id:
        return Decision("none", reason="off")
    skipped = eligible(settings, surface)
    if skipped:
        return Decision("none", reason=skipped)
    state = tracker.touch(session_id)
    state.surface = surface
    if state.cycle_offered:
        return Decision("none", reason="already_offered_this_cycle")

    messages = max(len(history or []), state.messages)
    tokens, source = current_tokens(settings, state, history, user_message)
    limit, limit_source = threshold_tokens(settings, compress_at)
    trigger = ""
    if tokens >= limit:
        trigger = "tokens"
    elif settings.threshold_messages and messages >= settings.threshold_messages:
        trigger = "messages"
    def decision(action: str, reason: str = "", offers: int = 0) -> Decision:
        return Decision(
            action, reason=reason, trigger=trigger, tokens=tokens, token_source=source, messages=messages,
            limit_tokens=limit, limit_source=limit_source, compress_at=compress_at, offers=offers,
        )

    if not trigger:
        return decision("none", "below_threshold")

    chain = tracker.chain(state.chain)
    if chain.get("handed_over"):
        tracker.mark_cycle_logged(session_id)
        return decision("suppressed", "handed_over")
    if int(chain.get("offers", 0)) >= settings.max_offers_per_chain:
        tracker.mark_cycle_logged(session_id)
        return decision("suppressed", "max_offers", int(chain.get("offers", 0)))
    if not settings.offers:
        tracker.mark_cycle_logged(session_id)
        return decision("would_offer")
    offers = tracker.record_offer(session_id)
    return decision("offer", offers=offers)
