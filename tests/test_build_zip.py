"""Tests of tools/build_skill_zip.py: layout the Claude Desktop upload expects, reproducibility, content."""

import hashlib
import importlib.util
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "tidy-context"


def load():
    spec = importlib.util.spec_from_file_location("build_skill_zip", ROOT / "tools" / "build_skill_zip.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(tmp_path, name="a"):
    tool = load()
    out = tmp_path / name
    assert tool.main(["--worktree", "--out", str(out)]) == 0
    files = list(out.glob("*.zip"))
    assert len(files) == 1
    return files[0]


def test_zip_layout_is_one_root_folder_with_skill_md(tmp_path):
    path = build(tmp_path)
    sys.path.insert(0, str(ROOT / "core"))
    from tidy_context_core.version import __version__
    assert path.name == f"tidy-context-skill-{__version__}.zip"
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        names = z.namelist()
        assert names[0] == "tidy-context/"
        assert all(n.startswith("tidy-context/") for n in names)
        assert "tidy-context/SKILL.md" in names
        assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)
        assert {"tidy-context/scripts/tidy_context.py", "tidy-context/references/claude-desktop.md"} <= set(names)


def test_zip_content_equals_skill_folder(tmp_path):
    path = build(tmp_path)
    with zipfile.ZipFile(path) as z:
        packed = {n[len("tidy-context/"):]: z.read(n) for n in z.namelist() if not n.endswith("/")}
    on_disk = {
        "/".join(p.relative_to(SKILL).parts): p.read_bytes()
        for p in SKILL.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }
    assert packed == on_disk


def test_zip_is_reproducible(tmp_path):
    first = build(tmp_path, "a")
    second = build(tmp_path, "b")
    assert hashlib.sha256(first.read_bytes()).hexdigest() == hashlib.sha256(second.read_bytes()).hexdigest()
    tool = load()
    assert tool.main(["--worktree", "--verify", str(first)]) == 0
    first_copy = tmp_path / "tampered.zip"
    first_copy.write_bytes(first.read_bytes() + b"x")
    assert tool.main(["--worktree", "--verify", str(first_copy)]) == 1


def test_zip_timestamps_and_modes_are_fixed(tmp_path):
    path = build(tmp_path)
    with zipfile.ZipFile(path) as z:
        assert {i.date_time for i in z.infolist()} == {(1980, 1, 1, 0, 0, 0)}
        assert {i.create_system for i in z.infolist()} == {3}


def test_unpacked_skill_runs(tmp_path):
    path = build(tmp_path)
    target = tmp_path / "skills"
    with zipfile.ZipFile(path) as z:
        z.extractall(target)
    home = tmp_path / "home"
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "TIDY_CONTEXT_HOME": str(home)}
    done = subprocess.run([sys.executable, "-I", str(target / "tidy-context" / "scripts" / "tidy_context.py"), "status"],
                          capture_output=True, text=True, env=env, cwd=str(tmp_path), timeout=60)
    assert done.returncode == 0 and '"ok": true' in done.stdout


@pytest.mark.skipif(not (ROOT / ".git").exists() or shutil.which("git") is None, reason="needs a git checkout")
def test_git_mode_matches_head_listing(tmp_path):
    tool = load()
    tracked = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", "HEAD", "skills/tidy-context/"],
                             capture_output=True, text=True).stdout.split()
    if not tracked:
        pytest.skip("skill not committed yet")
    entries = tool.entries_from_git("HEAD")
    assert sorted("skills/tidy-context/" + rel for rel, _, _ in entries) == sorted(tracked)
