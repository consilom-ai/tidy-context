"""Hermes adapter: wires the core into Hermes' hooks, one tool and one slash command.

Everything the user sees goes through the same two channels on every surface (terminal, desktop, messaging):
the one-time saving tip that the agent says in the chat, and (only for an optional handover) the file path
it names afterwards. Nothing is sent
anywhere by the plugin; there is no card, no channel message, no second agent.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from . import hermes_compat as compat
from .tidy_context_core import offer as offer_mod
from .tidy_context_core import policy
from .tidy_context_core.eventlog import log_event
from .tidy_context_core.finish import finish as finish_handover
from .tidy_context_core.measure import prompt_tokens_from_usage
from .tidy_context_core.settings import Settings
from .tidy_context_core.store import latest_handover
from .tidy_context_core.tracker import Tracker
from .tidy_context_core.version import BUILD

logger = logging.getLogger(__name__)

TOOL_NAME = "tidy_context_finish"
TOOLSET = "tidy-context"
COMMAND = "tidy-context"
# Hermes' manual compaction; "/compress <focus>" keeps the focus topic (gateway/slash_commands_session.py, read 02.12.2026)
COMPACT_COMMAND = "/compress <focus>"
DOCS_URL = "https://hermes-agent.nousresearch.com/docs/user-guide/configuration"

# (config key under compression:, test for "off", what it does). Verified in the Hermes docs, 02.12.2026.
SWITCHES = [
    ("threshold_tokens", lambda v: not v, "Absolute cap: compaction starts no later than this token count, whatever the model window."),
    ("proactive_prune_tokens", lambda v: not v, "Prunes old bulky tool results without a model call once the history passes this size (breaks the prompt cache once per prune)."),
    ("idle_compact_after_seconds", lambda v: not v, "Compacts a chat you come back to after this many idle seconds, before the first reply."),
    ("tail_mode", lambda v: v == "legacy", "'lean' (default) keeps a smaller verbatim tail after compaction; 'legacy' keeps more."),
]

TOOL_SCHEMA: Dict[str, Any] = {
    "name": TOOL_NAME,
    "description": (
        "Optional: finish a handover that the user agreed to: checks the handover file you wrote (required "
        "headings, no credentials) and returns the continuation text for the new conversation. It sends nothing "
        "and creates nothing outside the handover folder. Call it only after the user said yes to a handover."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Absolute path of the handover markdown file."},
            "topic": {"type": "string", "description": "Short topic of the conversation (max 120 characters)."},
            "opening_summary": {
                "type": "string",
                "description": "2-3 sentences: where things stand and the first next step. No credentials.",
            },
        },
        "required": ["file_path", "topic", "opening_summary"],
    },
}


class HermesAdapter:
    def __init__(
        self,
        ctx: Any,
        tracker: Optional[Tracker] = None,
        clock: Callable[[], float] = time.time,
        session_env: Callable[..., str] = compat.session_env,
        config_reader: Callable[[], dict] = compat.read_config,
    ) -> None:
        self.ctx = ctx
        self.clock = clock
        self.session_env = session_env
        self.config_reader = config_reader
        self.tracker = tracker or Tracker(store=getattr(ctx, "state", None), clock=clock)
        self._settings: Optional[Settings] = None
        self._settings_at = 0.0

    # ---- settings and paths ------------------------------------------
    def settings(self) -> Settings:
        now = self.clock()
        if self._settings is None or now - self._settings_at > 5.0:
            self._settings = Settings.load(self.ctx.get_config)
            self._settings_at = now
        return self._settings

    def handover_dir(self, cfg: Optional[Settings] = None) -> Path:
        cfg = cfg or self.settings()
        return (cfg.handover_dir or compat.data_dir() / "handovers").expanduser()

    def log(self, event: str, **fields: Any) -> None:
        try:
            cfg = self.settings()
            log_event(cfg.log_file or compat.data_dir() / "events.log", event, **fields)
        except Exception:
            pass

    def eligible(self, cfg: Settings, platform: str) -> Optional[str]:
        reason = policy.eligible(cfg, platform)
        if reason:
            return reason
        # Hermes-specific non-human runs that still carry an interactive-looking platform name
        if self.session_env("HERMES_KANBAN_TASK", "") or self.session_env("HERMES_CRON_SESSION", "") == "1":
            return "background_run"
        if compat.call_if_present(self.ctx, "in_delegated_child", False):
            return "delegated_child"
        if compat.call_if_present(self.ctx, "fork_origin", ""):
            return "fork"
        return None

    def compress_at(self, context_length: Optional[int]) -> Optional[int]:
        return policy.compression_point(self.config_reader(), context_length)

    # ---- hooks -------------------------------------------------------
    def on_post_api_request(self, **kw: Any) -> None:
        try:
            cfg = self.settings()
            sid = kw.get("session_id") or ""
            if cfg.mode == "off" or not sid:
                return
            prompt = prompt_tokens_from_usage(kw.get("usage"))
            if not prompt:
                return
            state = self.tracker.touch(sid)
            state.tokens = int(prompt)
            state.output_tokens = int((kw.get("usage") or {}).get("output_tokens") or 0)
            state.token_source = "usage"
            state.messages = int(kw.get("message_count") or state.messages or 0)
            state.surface = kw.get("platform") or state.surface
            state.model = kw.get("model") or state.model
            if kw.get("context_length"):
                state.context_length = int(kw["context_length"])
            if cfg.log_measurements:
                self.log("measure", session=sid, surface=state.surface, model=state.model,
                         prompt_tokens=state.tokens, output_tokens=state.output_tokens, messages=state.messages,
                         context_length=state.context_length, compress_at=self.compress_at(state.context_length))
            self.tracker.save_if_due()
        except Exception as exc:
            self.log("error", hook="post_api_request", error=repr(exc))

    def on_pre_llm_call(self, **kw: Any) -> Optional[dict]:
        try:
            return self._pre_llm_call(**kw)
        except Exception as exc:
            self.log("error", hook="pre_llm_call", error=repr(exc))
            return None

    def _pre_llm_call(self, **kw: Any) -> Optional[dict]:
        cfg = self.settings()
        sid = kw.get("session_id") or ""
        platform = kw.get("platform") or ""
        if cfg.mode == "off" or not sid or self.eligible(cfg, platform):
            return None
        state = self.tracker.touch(sid)
        decision = policy.evaluate(
            cfg, self.tracker, sid, surface=platform, history=kw.get("conversation_history") or [],
            user_message=kw.get("user_message") or "", compress_at=self.compress_at(state.context_length),
        )
        if decision.action == "none":
            return None
        event = {"offer": "offered", "would_offer": "would_offer", "suppressed": "suppressed"}[decision.action]
        self.log(event, session=sid, surface=platform, mode=cfg.mode, reason=decision.reason or None,
                 offers=decision.offers or None, **decision.log_fields())
        if decision.action != "offer":
            return None
        text = offer_mod.build_offer(
            cfg, decision, handover_dir=self.handover_dir(cfg), finish_mode="tool", compact_command=COMPACT_COMMAND,
            clock=self.clock,
            on_error=lambda err: self.log("error", hook="instruction_file", error=err),
        )
        return {"context": text}

    def on_post_compaction(self, **kw: Any) -> None:
        try:
            cfg = self.settings()
            sid = kw.get("session_id") or ""
            if cfg.mode == "off" or not sid:
                return
            self.tracker.rearm_after_compaction(sid, kw.get("old_session_id") or "", kw.get("after_tokens"))
            self.log("compaction", session=sid, old_session=kw.get("old_session_id") or None,
                     before_tokens=kw.get("before_tokens"), after_tokens=kw.get("after_tokens"),
                     messages_removed=kw.get("messages_removed"), reason=kw.get("reason"))
        except Exception as exc:
            self.log("error", hook="post_compaction", error=repr(exc))

    # ---- tool --------------------------------------------------------
    def is_available(self) -> bool:
        try:
            return self.settings().offers
        except Exception:
            return False

    def handle_finish(self, args: Dict[str, Any], **kw: Any) -> str:
        try:
            cfg = self.settings()
            sid = kw.get("session_id") or self.session_env("HERMES_SESSION_ID", "")
            if not cfg.offers:
                return _json({"ok": False, "error": f"tidy-context is in mode '{cfg.mode}'; nothing was done."})
            if not sid:
                return _json({"ok": False, "error": "no session id available; nothing was done."})
            result = finish_handover(
                cfg, file_path=(args or {}).get("file_path"), topic=(args or {}).get("topic"),
                summary=(args or {}).get("opening_summary"), handover_dir=self.handover_dir(cfg),
                tracker=self.tracker, session_id=sid, clock=self.clock,
            )
            return _json(result)
        except Exception as exc:  # the model must always get an honest answer
            self.log("error", hook="finish", error=repr(exc))
            return _json({"ok": False, "error": f"internal error: {exc!r}"})

    # ---- slash command -----------------------------------------------
    def switches_report(self) -> str:
        """Read-only: which of Hermes' own saving switches are off, with the reason. Never writes config."""
        section = (self.config_reader() or {}).get("compression")
        section = section if isinstance(section, dict) else {}
        rows = []
        for key, off_when, hint in SWITCHES:
            value = section.get(key)
            state = "off" if off_when(value) else "on"
            rows.append(f"- compression.{key}: {value!r} ({state}). {hint}")
        rows.append(f"Docs: {DOCS_URL} (section Context Compression). This command only reads; change config.yaml yourself.")
        return "\n".join(rows)

    def handle_command(self, raw_args: str = "", **kw: Any) -> str:
        """/tidy-context [status|latest|switches]: plain text for every surface, including the desktop."""
        try:
            cfg = self.settings()
            word = (raw_args or "").strip().lower()
            directory = self.handover_dir(cfg)
            found = latest_handover(directory)
            if word in ("latest", "letzte", "last"):
                return str(found) if found else cfg_text(cfg, "no_handover", dir=str(directory))
            if word in ("switches", "spar", "sparen"):
                return self.switches_report()
            sid = kw.get("session_id") or ""
            state = self.tracker.get(sid) if sid and self.tracker.known(sid) else None
            limit, source = policy.threshold_tokens(cfg, self.compress_at(state.context_length if state else None))
            lines = [
                BUILD,
                f"mode: {cfg.mode}",
                f"tip at: about {limit:,} prompt tokens ({source}) or {cfg.threshold_messages} messages",
                f"handover folder: {directory}",
                f"latest handover: {found if found else '-'}",
                "more: /tidy-context latest | /tidy-context switches",
            ]
            if state and state.tokens:
                lines.insert(3, f"this chat: about {state.tokens:,} prompt tokens ({state.token_source}), {state.messages} messages")
            return "\n".join(lines)
        except Exception as exc:
            return f"tidy-context: error: {exc!r}"


def cfg_text(cfg: Settings, key: str, **values: Any) -> str:
    from .tidy_context_core import texts
    return texts.render(texts.pack(cfg.language)[key], values)


def _json(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)
