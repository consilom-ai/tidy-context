"""Vendor the core into the connectors and verify that the copies are byte-identical to the source.

    python3 tools/vendor.py          copy core/tidy_context_core into every connector and write CORE_SHA256
    python3 tools/vendor.py --check  verify only (exit 1 on any difference; used by the test suite)

The core is the single source of truth. Connectors carry a copy because a plugin or a skill must work as a
plain folder, without an install step. CORE_SHA256 lists one sha256 per core file.
"""

from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "core" / "tidy_context_core"
TARGETS = [
    ROOT / "hermes" / "tidy-context" / "tidy_context_core",
    ROOT / "skills" / "tidy-context" / "scripts" / "tidy_context_core",
]
SUMS = "CORE_SHA256"


def core_files(base: Path):
    return sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")


def digest(base: Path) -> dict:
    return {str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest() for p in core_files(base)}


def sums_text(table: dict) -> str:
    return "".join(f"{value}  {name}\n" for name, value in sorted(table.items()))


def vendor() -> None:
    table = digest(SOURCE)
    for target in TARGETS:
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (target.parent / SUMS).write_text(sums_text(table), encoding="utf-8")
        print(f"vendored {len(table)} files into {target.relative_to(ROOT)}")


def check() -> int:
    table = digest(SOURCE)
    expected = sums_text(table)
    problems = []
    for target in TARGETS:
        if not target.is_dir():
            problems.append(f"missing: {target.relative_to(ROOT)}")
            continue
        if digest(target) != table:
            problems.append(f"differs from core: {target.relative_to(ROOT)}")
        sums = target.parent / SUMS
        if not sums.is_file() or sums.read_text(encoding="utf-8") != expected:
            problems.append(f"stale or missing {SUMS}: {sums.relative_to(ROOT)}")
    for line in problems:
        print("FAIL " + line)
    if not problems:
        print(f"ok: {len(table)} core files identical in {len(TARGETS)} connectors")
    return 1 if problems else 0


if __name__ == "__main__":
    if "--check" in sys.argv[1:]:
        sys.exit(check())
    vendor()
    sys.exit(check())
