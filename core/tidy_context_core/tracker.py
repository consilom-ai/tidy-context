"""Per-session bookkeeping: last measured fill level, offer cycle, finish result.

Everything is persisted through a ``get/set`` backend (``store.JsonFileBackend`` or a host's key-value
store), so a restart cannot cause a second offer or a duplicate handover.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

STATE_KEY = "state"
PRUNE_AFTER_SECONDS = 30 * 24 * 3600
SAVE_INTERVAL_SECONDS = 20.0  # measurements arrive every few seconds; persist them at most this often


@dataclass
class SessionState:
    tokens: int = 0  # last measured prompt tokens (input + cache read + cache write)
    output_tokens: int = 0
    token_source: str = ""  # "usage" | "transcript" | "compaction"; empty = never measured
    messages: int = 0
    context_length: Optional[int] = None
    surface: str = ""
    model: str = ""
    chain: str = ""
    cycle_offered: bool = False  # an offer (or a would-offer log line) happened since the last compaction
    offered_at: float = 0.0
    steps: Dict[str, Any] = field(default_factory=dict)  # finish idempotency: the recorded result
    last_seen: float = 0.0

    PERSISTED = (
        "chain", "cycle_offered", "offered_at", "steps", "last_seen",
        # the last real measurement survives a restart (otherwise the first turn afterwards falls back to
        # the rough estimate, which misses the system prompt and tool schemas)
        "tokens", "output_tokens", "token_source", "messages", "context_length",
    )

    def to_json(self) -> dict:
        return {name: getattr(self, name) for name in self.PERSISTED}

    @classmethod
    def from_json(cls, data: dict) -> "SessionState":
        state = cls()
        for name in cls.PERSISTED:
            if name in data:
                setattr(state, name, data[name])
        return state


class Tracker:
    def __init__(self, store: Any = None, clock=time.time) -> None:
        self._store = store
        self._clock = clock
        self._lock = threading.RLock()
        self._sessions: Dict[str, SessionState] = {}
        self._chains: Dict[str, dict] = {}
        self._loaded = False
        self._last_save = 0.0

    # ---- persistence -------------------------------------------------
    def _load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        if self._store is None:
            return
        try:
            data = self._store.get(STATE_KEY, {}) or {}
        except Exception:
            return
        now = self._clock()
        for sid, raw in (data.get("sessions") or {}).items():
            if isinstance(raw, dict) and now - float(raw.get("last_seen", 0) or 0) < PRUNE_AFTER_SECONDS:
                self._sessions[sid] = SessionState.from_json(raw)
        for cid, raw in (data.get("chains") or {}).items():
            if isinstance(raw, dict) and now - float(raw.get("ts", 0) or 0) < PRUNE_AFTER_SECONDS:
                self._chains[cid] = raw

    def _save(self) -> None:
        if self._store is None:
            return
        self._last_save = self._clock()
        try:
            self._store.set(STATE_KEY, {
                "sessions": {sid: s.to_json() for sid, s in self._sessions.items() if s.last_seen},
                "chains": self._chains,
            })
        except Exception:
            pass  # state is best effort; the worst case is one extra offer after a restart

    # ---- sessions ----------------------------------------------------
    def get(self, session_id: str) -> SessionState:
        with self._lock:
            self._load()
            state = self._sessions.get(session_id)
            if state is None:
                state = SessionState(chain=session_id)
                self._sessions[session_id] = state
            if not state.chain:
                state.chain = session_id
            return state

    def touch(self, session_id: str) -> SessionState:
        with self._lock:
            state = self.get(session_id)
            state.last_seen = self._clock()
            return state

    def known(self, session_id: str) -> bool:
        with self._lock:
            self._load()
            return session_id in self._sessions

    def save(self) -> None:
        with self._lock:
            self._save()

    def save_if_due(self, interval: float = SAVE_INTERVAL_SECONDS) -> bool:
        """Persist at most once per ``interval`` seconds (used for the frequent measurements)."""
        with self._lock:
            if self._clock() - self._last_save < interval:
                return False
            self._save()
            return True

    # ---- chains (a session chain survives compaction) ----------------
    def chain(self, chain_id: str) -> dict:
        with self._lock:
            self._load()
            return self._chains.setdefault(chain_id, {"offers": 0, "handed_over": False, "ts": self._clock()})

    def record_offer(self, session_id: str) -> int:
        with self._lock:
            state = self.touch(session_id)
            chain = self.chain(state.chain)
            chain["offers"] = int(chain.get("offers", 0)) + 1
            chain["ts"] = self._clock()
            state.cycle_offered = True
            state.offered_at = self._clock()
            self._save()
            return chain["offers"]

    def mark_cycle_logged(self, session_id: str) -> None:
        with self._lock:
            self.touch(session_id).cycle_offered = True

    def mark_handed_over(self, session_id: str) -> None:
        with self._lock:
            state = self.touch(session_id)
            chain = self.chain(state.chain)
            chain["handed_over"] = True
            chain["ts"] = self._clock()
            self._save()

    def rearm_after_compaction(self, session_id: str, old_session_id: str, after_tokens: Optional[int]) -> SessionState:
        """A compaction starts a new offer cycle. The chain (offer count) is kept."""
        with self._lock:
            self._load()
            if old_session_id and old_session_id != session_id:
                old = self.get(old_session_id)
                state = self.get(session_id)
                state.chain = old.chain
                state.steps = dict(old.steps)
                state.surface = state.surface or old.surface
                state.context_length = state.context_length or old.context_length
            else:
                state = self.get(session_id)
            state.cycle_offered = False
            state.offered_at = 0.0
            if after_tokens:
                state.tokens = int(after_tokens)
                state.output_tokens = 0
                state.token_source = "compaction"
            state.last_seen = self._clock()
            self._save()
            return state
