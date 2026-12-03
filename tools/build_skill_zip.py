"""Build the skill ZIP that Claude Desktop (and other ZIP-based skill uploads) needs.

    python3 tools/build_skill_zip.py                  build dist/tidy-context-skill-<version>.zip from git HEAD
    python3 tools/build_skill_zip.py --ref v0.2.2     build from another commit or tag
    python3 tools/build_skill_zip.py --worktree       build from the files on disk (uncommitted work, or a
                                                      checkout without .git, e.g. a downloaded source archive)
    python3 tools/build_skill_zip.py --out some/dir   write somewhere else
    python3 tools/build_skill_zip.py --verify FILE    rebuild in memory and compare byte for byte (exit 1 if different)

(On Windows write ``python`` instead of ``python3``.)

The ZIP holds one folder, ``tidy-context/``, at its root with ``SKILL.md`` directly inside, which is the
layout the upload dialog expects. Everything comes from ``skills/tidy-context/`` of the chosen commit.

Reproducible: entries are sorted, every timestamp is 1980-01-01 00:00, file modes are fixed, the compression
level is fixed. The same skill folder gives the same bytes with the same Python and zlib build; another zlib
build may compress to other bytes (the unpacked files are identical either way, which ``--verify`` does not
check; use ``unzip -l`` or compare the folder). Standard library plus the git program (not needed with
--worktree).
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import List, Optional, Tuple

BUILD = "build_skill_zip 1.0"
ROOT = Path(__file__).resolve().parents[1]
SKILL_REL = "skills/tidy-context"
FOLDER = "tidy-context"  # the folder inside the ZIP; must equal the skill name
DOS_EPOCH = (1980, 1, 1, 0, 0, 0)
SKIP_PARTS = {"__pycache__", ".DS_Store"}
SKIP_SUFFIXES = {".pyc", ".pyo"}

Entry = Tuple[str, bytes, bool]  # (path relative to the skill folder, content, executable)


def _git(*args: str) -> bytes:
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)
    if done.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def entries_from_git(ref: str) -> List[Entry]:
    listing = _git("ls-tree", "-r", "-z", ref, "--", SKILL_REL + "/").split(b"\0")
    out: List[Entry] = []
    for line in listing:
        if not line:
            continue
        meta, _, name = line.partition(b"\t")
        mode, kind, _sha = meta.decode("ascii").split()
        if kind != "blob":
            continue
        rel = name.decode("utf-8")[len(SKILL_REL) + 1:]
        out.append((rel, _git("show", f"{ref}:{SKILL_REL}/{rel}"), mode == "100755"))
    return out


def entries_from_worktree() -> List[Entry]:
    base = ROOT / SKILL_REL
    out: List[Entry] = []
    for path in sorted(base.rglob("*")):
        rel_parts = path.relative_to(base).parts
        if not path.is_file() or SKIP_PARTS & set(rel_parts) or path.suffix in SKIP_SUFFIXES:
            continue
        out.append(("/".join(rel_parts), path.read_bytes(), bool(path.stat().st_mode & 0o111)))
    return out


def skill_version(entries: List[Entry]) -> str:
    skill = next((data for rel, data, _ in entries if rel == "SKILL.md"), None)
    if skill is None:
        raise SystemExit("no SKILL.md in " + SKILL_REL)
    match = re.search(rb"^version:\s*([0-9][^\s]*)\s*$", skill, re.M)
    if not match:
        raise SystemExit("no version line in SKILL.md")
    return match.group(1).decode("ascii")


def build_bytes(entries: List[Entry]) -> bytes:
    """The ZIP as bytes: one root folder, sorted, fixed timestamps and modes."""
    import io

    if not any(rel == "SKILL.md" for rel, _, _ in entries):
        raise SystemExit("refusing to build: SKILL.md is missing")
    buffer = io.BytesIO()
    dirs = {FOLDER}
    for rel, _, _ in entries:
        parts = rel.split("/")[:-1]
        for i in range(len(parts)):
            dirs.add(FOLDER + "/" + "/".join(parts[: i + 1]))
    with zipfile.ZipFile(buffer, "w") as archive:
        names: List[Tuple[str, Optional[Entry]]] = [(d + "/", None) for d in dirs]
        names += [(FOLDER + "/" + e[0], e) for e in entries]
        for name, entry in sorted(names, key=lambda item: item[0]):
            info = zipfile.ZipInfo(name, date_time=DOS_EPOCH)
            info.create_system = 3  # Unix, whatever platform builds it
            if entry is None:
                info.external_attr = (0o040755 << 16) | 0x10
                archive.writestr(info, b"")
            else:
                info.external_attr = (0o100755 if entry[2] else 0o100644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, entry[1], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return buffer.getvalue()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build the tidy-context skill ZIP (see the module docstring).")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--ref", help="git commit or tag to build from (default: HEAD)")
    source.add_argument("--worktree", action="store_true", help="build from the files on disk instead of a commit")
    parser.add_argument("--out", help="output folder (default: dist/ in the repository)")
    parser.add_argument("--verify", metavar="ZIP", help="compare an existing ZIP with a fresh build, byte for byte")
    args = parser.parse_args(argv)

    use_git = not args.worktree and (ROOT / ".git").exists()
    if args.ref and not use_git:
        raise SystemExit("--ref needs a git checkout")
    ref = args.ref or "HEAD"
    entries = entries_from_git(ref) if use_git else entries_from_worktree()
    if not entries:
        raise SystemExit(f"no files found under {SKILL_REL}")
    version = skill_version(entries)
    data = build_bytes(entries)
    digest = hashlib.sha256(data).hexdigest()
    origin = f"git {ref} ({_git('rev-parse', '--short', ref).decode().strip()})" if use_git else "worktree"

    if args.verify:
        existing = Path(args.verify).read_bytes()
        same = existing == data
        print(f"{BUILD}: {'IDENTICAL' if same else 'DIFFERENT'} to a fresh build from {origin}; "
              f"given sha256 {hashlib.sha256(existing).hexdigest()}, fresh sha256 {digest}")
        return 0 if same else 1

    out_dir = Path(args.out) if args.out else ROOT / "dist"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{FOLDER}-skill-{version}.zip"
    target.write_bytes(data)
    print(f"{BUILD}: wrote {target}")
    print(f"source: {origin}; skill version {version}; {len(entries)} files; {len(data)} bytes")
    print(f"sha256: {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
