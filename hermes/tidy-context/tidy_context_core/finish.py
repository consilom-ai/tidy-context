"""The finish step: check the handover file, record it, return the path and the continuation text.

It sends nothing and creates nothing outside the handover directory. The agent tells the user the path;
the user pastes the continuation text into a new conversation.
"""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from . import texts, validate
from .eventlog import log_event
from .settings import Settings
from .tracker import Tracker


def _clean_line(value: Any, limit: int) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def continuation_text(settings: Settings, topic: str, summary: str, file: str) -> str:
    return texts.render(texts.pack(settings.language)["continuation"], {"topic": topic, "summary": summary, "file": file})


def finish(
    settings: Settings,
    *,
    file_path: Any,
    topic: Any,
    summary: Any,
    handover_dir: Path,
    tracker: Optional[Tracker] = None,
    session_id: str = "",
    clock: Callable[[], float] = time.time,
) -> Dict[str, Any]:
    """Validate and record a handover. Idempotent per session when a tracker and session id are given."""
    log_path = settings.log_file
    state = tracker.get(session_id) if (tracker and session_id) else None
    if state is not None and state.steps.get("complete"):
        done = state.steps
        log_event(log_path, "finish", session=session_id, result="already_complete")
        return {"ok": True, "already_done": True, "path": done.get("path"),
                "continuation_message": continuation_text(settings, done.get("topic", ""), done.get("summary", ""), done.get("path", ""))}

    topic_clean = _clean_line(topic, 120)
    summary_clean = str(summary or "").strip()[:1500]
    if not topic_clean or not summary_clean:
        return {"ok": False, "error": "topic and summary are required; nothing was done."}
    leaks = validate.check_text_for_secrets(settings, topic_clean, summary_clean)
    if leaks:
        log_event(log_path, "finish", session=session_id or None, result="refused_secret_in_summary", hits=leaks)
        return {"ok": False, "error": "topic/summary look like they contain a credential "
                                      f"({', '.join(leaks)}); remove it and retry. Nothing was done."}
    checked = validate.check_file(settings, file_path, handover_dir)
    if not checked["ok"]:
        log_event(log_path, "finish", session=session_id or None, result="file_invalid",
                  error=checked.get("error"), hits=checked.get("hits"))
        return {"ok": False, "error": checked["error"]}

    path = checked["path"]
    message = continuation_text(settings, topic_clean, summary_clean, path)
    if state is not None and tracker is not None:
        state.steps = {"complete": True, "path": path, "topic": topic_clean, "summary": summary_clean, "at": clock()}
        tracker.mark_handed_over(session_id)
        tracker.save()
    log_event(log_path, "finish", session=session_id or None, result="ok", file=path,
              tokens=state.tokens if state is not None and state.tokens else None,
              bytes=checked["bytes"], chars=checked["chars"])
    return {"ok": True, "path": path, "bytes": checked["bytes"], "chars": checked["chars"],
            "continuation_message": message,
            "next": "Tell the user the file path and give them continuation_message to paste into a new conversation."}
