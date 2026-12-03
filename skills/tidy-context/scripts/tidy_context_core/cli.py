"""Command line: the one piece of code every connector can call (``python -m tidy_context_core ...``, ``python3`` on Linux and macOS).

Prints one JSON object on stdout. Exit codes: 0 = ok, 1 = a negative result (file invalid, no offer),
2 = usage or internal error. No network access, no model call, standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import offer as offer_mod
from . import policy, validate
from .finish import finish as finish_handover
from .eventlog import log_event
from .measure import Measurement, measure_transcript
from .settings import Settings
from .store import JsonFileBackend, default_handover_dir, default_home, latest_handover
from .tracker import Tracker
from .version import BUILD


class UsageError(Exception):
    """A bad argument value; reported as one JSON line with exit code 2."""


def _emit(payload: Dict[str, Any], code: int = 0) -> int:
    payload.setdefault("build", BUILD)
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return code


def _home(args: argparse.Namespace) -> Path:
    return Path(args.home).expanduser() if args.home else default_home()


def _load_settings(args: argparse.Namespace, home: Path) -> Settings:
    config_path = Path(args.config).expanduser() if args.config else Path(os.environ.get("TIDY_CONTEXT_CONFIG") or home / "config.json")
    data: Dict[str, Any] = {}
    if config_path.is_file():
        try:
            loaded = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, ValueError):
            pass  # a broken config file falls back to the defaults
    if args.lang:
        data["language"] = args.lang
    if args.handover_dir:
        data["handover_dir"] = args.handover_dir
    if args.threshold_tokens:
        data["threshold_tokens"] = args.threshold_tokens
    data.setdefault("log_file", str(home / "events.log"))
    return Settings.from_mapping(data)


def _handover_dir(settings: Settings, home: Path) -> Path:
    return (settings.handover_dir or default_handover_dir(home)).expanduser()


def _quote(value: str) -> str:
    return f'"{value}"' if any(ch.isspace() for ch in value) else value


def _default_cli_command() -> str:
    """How the offer text tells the agent to call this CLI again: with the Python that runs now (on Windows
    that is ``python``, not ``python3``), so the command works wherever this one worked."""
    python = _quote(sys.executable) if sys.executable else "python3"
    script = sys.argv[0]
    if script and os.path.isfile(script) and not script.endswith("__main__.py"):
        return f"{python} {_quote(os.path.abspath(script))}"
    return f"{python} -m tidy_context_core"


def _measurement(args: argparse.Namespace) -> Optional[Measurement]:
    if getattr(args, "transcript", None):
        file = Path(args.transcript).expanduser()
        if not file.is_file():
            raise UsageError(f"Transcript file not found: {args.transcript}")
        return measure_transcript(file)
    if getattr(args, "tokens", None):
        return Measurement(tokens=int(args.tokens), output_tokens=int(args.output_tokens or 0), source="argument")
    return None


def cmd_version(args: argparse.Namespace) -> int:
    return _emit({"ok": True})


def cmd_measure(args: argparse.Namespace) -> int:
    found = _measurement(args)
    if found is None:
        return _emit({"ok": False, "error": "no usage block found (give --transcript FILE with a Claude Code "
                                            "transcript or --tokens N)"}, 1)
    payload = {"ok": True, **found.to_dict()}
    if args.context_length:
        payload["context_length"] = int(args.context_length)
        payload["fill_percent"] = round(100.0 * found.tokens / int(args.context_length), 1)
    return _emit(payload)


def cmd_offer(args: argparse.Namespace) -> int:
    home = _home(args)
    settings = _load_settings(args, home)
    found = _measurement(args)
    tracker = Tracker(store=JsonFileBackend(home / "state.json"))
    session = args.session or (found.session_id if found else "") or "default"
    state = tracker.touch(session)
    if found:
        state.tokens, state.output_tokens, state.token_source = found.tokens, found.output_tokens, "transcript" if found.source == "transcript" else "usage"
        state.model = found.model or state.model
    if args.messages:
        state.messages = int(args.messages)
    if args.context_length:
        state.context_length = int(args.context_length)
    decision = policy.evaluate(
        settings, tracker, session, surface=args.surface, compress_at=int(args.compress_at) if args.compress_at else None,
    )
    tracker.save()
    log_event(settings.log_file, decision.action if decision.action != "none" else "no_offer",
              session=session, reason=decision.reason or None, **decision.log_fields())
    payload: Dict[str, Any] = {"ok": True, "action": decision.action, "reason": decision.reason, "session": session,
                               **decision.log_fields()}
    if decision.action == "offer":
        payload["text"] = offer_mod.build_offer(
            settings, decision, handover_dir=_handover_dir(settings, home), finish_mode="cli",
            cli_command=args.cli_command or _default_cli_command(), compact_command=args.compact_command or "",
        )
    return _emit(payload, 0 if decision.action == "offer" else 1)


def cmd_check(args: argparse.Namespace) -> int:
    home = _home(args)
    settings = _load_settings(args, home)
    result = validate.check_file(settings, args.file, _handover_dir(settings, home))
    return _emit(result, 0 if result["ok"] else 1)


def cmd_finish(args: argparse.Namespace) -> int:
    home = _home(args)
    settings = _load_settings(args, home)
    tracker = Tracker(store=JsonFileBackend(home / "state.json")) if args.session else None
    result = finish_handover(
        settings, file_path=args.file, topic=args.topic, summary=args.summary,
        handover_dir=_handover_dir(settings, home), tracker=tracker, session_id=args.session or "",
    )
    return _emit(result, 0 if result["ok"] else 1)


def cmd_latest(args: argparse.Namespace) -> int:
    home = _home(args)
    settings = _load_settings(args, home)
    directory = _handover_dir(settings, home)
    found = latest_handover(directory)
    if found is None:
        return _emit({"ok": False, "error": "no handover file found", "dir": str(directory)}, 1)
    return _emit({"ok": True, "path": str(found), "modified": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(found.stat().st_mtime))})


def cmd_status(args: argparse.Namespace) -> int:
    home = _home(args)
    settings = _load_settings(args, home)
    limit, source = policy.threshold_tokens(settings, None)
    directory = _handover_dir(settings, home)
    found = latest_handover(directory)
    return _emit({
        "ok": True, "mode": settings.mode, "language": settings.language,
        "threshold_tokens": limit, "threshold_source": source, "threshold_messages": settings.threshold_messages,
        "max_offers_per_chain": settings.max_offers_per_chain, "required_sections": settings.required_sections,
        "home": str(home), "handover_dir": str(directory), "latest_handover": str(found) if found else None,
    })


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tidy-context", description="Keep long AI chats lean: measure, offer a handover, check the handover file.")
    def common_args(p: argparse.ArgumentParser, suppress: bool) -> None:
        default = argparse.SUPPRESS if suppress else None  # global options work before or after the subcommand
        p.add_argument("--home", default=default, help="state directory (default: $TIDY_CONTEXT_HOME or ~/.tidy-context)")
        p.add_argument("--config", default=default, help="JSON settings file (default: <home>/config.json)")
        p.add_argument("--lang", choices=("en", "de"), default=default, help="language of the texts")
        p.add_argument("--handover-dir", default=default, help="where handover files live (default: <home>/handovers)")
        p.add_argument("--threshold-tokens", type=int, default=default, help="offer a handover at this prompt size")

    common_args(parser, suppress=False)
    sub = parser.add_subparsers(dest="command", required=True)
    original_add = sub.add_parser

    def add_parser(*a, **kw):
        p = original_add(*a, **kw)
        common_args(p, suppress=True)
        return p

    sub.add_parser = add_parser  # type: ignore[method-assign]

    sub.add_parser("version", help="print the build label").set_defaults(func=cmd_version)

    def source_args(p: argparse.ArgumentParser) -> None:
        p.add_argument("--transcript", help="Claude Code transcript file (JSON lines)")
        p.add_argument("--tokens", type=int, help="prompt size in tokens, if you already know it")
        p.add_argument("--output-tokens", type=int, help="output tokens of the last reply (with --tokens)")
        p.add_argument("--context-length", type=int, help="context window of the model, for the fill percentage")

    p = sub.add_parser("measure", help="print the current prompt size")
    source_args(p)
    p.set_defaults(func=cmd_measure)

    p = sub.add_parser("offer", help="decide whether to give the one-time saving tip now (compact, optional handover); "
                                     "prints the text if so (exit 0), else exit 1")
    source_args(p)
    p.add_argument("--session", help="session id (default: taken from the transcript, else 'default')")
    p.add_argument("--surface", default="cli", help="where the chat runs (default: cli)")
    p.add_argument("--messages", type=int, help="number of messages so far")
    p.add_argument("--compress-at", type=int, help="prompt size where the tool compacts by itself, if known")
    p.add_argument("--cli-command", help="how the agent should call this CLI in the offer text")
    p.add_argument("--compact-command", help="the tool's own compaction command for the tip, e.g. /compact (default: generic hint)")
    p.set_defaults(func=cmd_offer)

    p = sub.add_parser("check", help="check a handover file (headings, credentials); exit 1 if it fails")
    p.add_argument("file")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("finish", help="check and record a handover; prints the continuation text")
    p.add_argument("file")
    p.add_argument("--topic", required=True)
    p.add_argument("--summary", required=True)
    p.add_argument("--session", help="session id; with it the call is idempotent and the chain gets no further offer")
    p.set_defaults(func=cmd_finish)

    sub.add_parser("latest", help="path of the newest handover file").set_defaults(func=cmd_latest)
    sub.add_parser("status", help="effective settings and paths").set_defaults(func=cmd_status)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse exits with 2 on usage errors, 0 on --help
        return int(exc.code or 0)
    try:
        return args.func(args)
    except UsageError as exc:  # bad argument value (e.g. a path that does not exist): exit 2, clear text
        return _emit({"ok": False, "error": str(exc)}, 2)
    except Exception as exc:  # never a traceback for the agent: one JSON line with the reason
        return _emit({"ok": False, "error": f"internal error: {exc!r}"}, 2)


if __name__ == "__main__":
    sys.exit(main())
