"""Build the one-turn offer text that a host adds next to the user's message."""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from . import texts
from .policy import Decision
from .settings import Settings


def _fmt_number(number: int, language: str) -> str:
    text = f"{int(number):,}"
    return text.replace(",", ".") if language == "de" else text


def build_offer(
    settings: Settings,
    decision: Decision,
    *,
    handover_dir: Path,
    finish_mode: str = "tool",  # "tool" (host registers tidy_context_finish) | "cli" (agent runs the CLI)
    cli_command: str = "tidy-context",
    compact_command: str = "",  # the host's own compaction command, e.g. "/compress" (Hermes); empty = generic hint
    clock: Callable[[], float] = time.time,
    on_error: Optional[Callable[[str], None]] = None,
) -> str:
    lang = texts.pack(settings.language)
    template = settings.instruction
    if settings.instruction_file:
        try:
            template = Path(settings.instruction_file).read_text(encoding="utf-8")
        except Exception as exc:
            if on_error:
                on_error(repr(exc))
    template = template or lang["instruction"]
    tokens = decision.tokens
    approx = int(round(tokens / 1000.0)) * 1000
    if decision.compress_at:
        limit_note = texts.render(lang["note_compress"], {"compress_at": _fmt_number(decision.compress_at, settings.language)})
    else:
        limit_note = texts.render(lang["note_threshold"], {"threshold": _fmt_number(decision.limit_tokens or 0, settings.language)})
    question = texts.render(settings.question or lang["question"], {"tokens_approx": _fmt_number(approx, settings.language)})
    finish_step = texts.render(lang["finish_step_cli" if finish_mode == "cli" else "finish_step_tool"], {"cli_command": cli_command})
    stamp = datetime.fromtimestamp(clock())
    values: Dict[str, Any] = {
        "tokens": _fmt_number(tokens, settings.language),
        "tokens_approx": _fmt_number(approx, settings.language),
        "limit_note": limit_note,
        "question": question,
        "messages": decision.messages,
        "sections": ", ".join(settings.required_sections),
        "sections_list": "\n".join(f"## {name}" for name in settings.required_sections),
        "sections_count": len(settings.required_sections),
        "suggested_path": f"{handover_dir}/{stamp.strftime('%Y-%m-%d')}_<topic-slug>.md",
        "handover_dir": str(handover_dir),
        "date": stamp.strftime("%Y-%m-%d"),
        "finish_step": finish_step,
        "compact_command": compact_command.strip() or lang["compact_default"],
    }
    return texts.render(template, values)
