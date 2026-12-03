"""Cheap, offline secret scan for handover files. Reports pattern names and line numbers, never values."""

from __future__ import annotations

import re
from typing import Iterable, List, Tuple

# (name, regex). Deliberately conservative: a false positive blocks one handover and the agent is told
# which line to clean up; a false negative would write a credential into a file that travels.
BUILTIN_PATTERNS: List[Tuple[str, str]] = [
    ("private-key-block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("aws-access-key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("slack-token", r"\bxox[abprs]-[0-9A-Za-z-]{10,}"),
    ("github-token", r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}\b"),
    ("anthropic-key", r"\bsk-ant-[A-Za-z0-9_-]{20,}"),
    ("openai-style-key", r"\bsk-[A-Za-z0-9]{32,}\b"),
    ("google-api-key", r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    ("bearer-token", r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{24,}"),
    ("url-with-password", r"[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s:@]{3,}@"),
    (
        "assigned-secret",
        r"(?i)\b(?:password|passwort|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|token)\b"
        r"\s*[:=]\s*[\"']?[A-Za-z0-9/+_.=!$%&#@^~-]{8,}",
    ),
]


def compile_patterns(extra: Iterable[str] = ()) -> List[Tuple[str, "re.Pattern[str]"]]:
    compiled = [(name, re.compile(rx)) for name, rx in BUILTIN_PATTERNS]
    for index, rx in enumerate(extra):
        try:
            compiled.append((f"custom-{index + 1}", re.compile(rx)))
        except re.error:
            continue  # a broken custom pattern must not disable the built-in scan
    return compiled


def scan(text: str, extra: Iterable[str] = ()) -> List[Tuple[str, int]]:
    """Return [(pattern_name, line_number)] for every hit; values are never returned."""
    hits: List[Tuple[str, int]] = []
    patterns = compile_patterns(extra)
    for number, line in enumerate(text.splitlines(), start=1):
        for name, rx in patterns:
            if rx.search(line):
                hits.append((name, number))
    return hits
