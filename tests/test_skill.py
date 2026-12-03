"""Tests of the skill folder: format, links, and that the script runs from a bare copy."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "tidy-context"


def frontmatter(text):
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert match, "no frontmatter"
    data = {}
    for line in match.group(1).splitlines():
        if re.match(r"^[a-z_]+:", line):
            key, _, value = line.partition(":")
            data[key] = value.strip()
    return data


def test_skill_md_format():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert len(text.splitlines()) < 500
    meta = frontmatter(text)
    assert meta["name"] == "tidy-context" == SKILL.name
    assert 20 < len(meta["description"]) <= 1024
    assert meta["description"].startswith("Use when")


def test_referenced_files_exist():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for ref in set(re.findall(r"references/[\w.-]+\.md", text)):
        assert (SKILL / ref).is_file(), ref
    assert (SKILL / "scripts" / "tidy_context.py").is_file()


def test_version_and_focus_match_everywhere():
    sys.path.insert(0, str(ROOT / "core"))
    from tidy_context_core.version import __version__
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert frontmatter(text)["version"] == __version__ and f"tidy-context {__version__}" in text
    for readme in ("README.md", "README.de.md"):
        assert f"version {__version__}" in (ROOT / readme).read_text(encoding="utf-8").replace("Version", "version")
    # 0.2.0: token saving is the purpose; the handover is a separate safeguard outside the habit list
    habits = text.split("## The 4 saving habits", 1)[1].split("## Cost rule", 1)[0]
    assert "handover" not in habits.lower()
    assert "## Safeguard, not a saving: handover file" in text


def test_every_cli_command_in_skill_exists():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    commands = set(re.findall(r"scripts/tidy_context\.py (\w+)", text))
    assert {"status", "measure", "offer", "check", "finish", "latest"} <= commands
    sys.path.insert(0, str(ROOT / "core"))
    from tidy_context_core.cli import build_parser
    known = set(build_parser()._subparsers._group_actions[0].choices)
    assert commands <= known


def test_script_runs_from_a_bare_copy(tmp_path):
    copy = tmp_path / "skills" / "tidy-context"
    shutil.copytree(SKILL, copy)
    home = tmp_path / "home"
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "TIDY_CONTEXT_HOME": str(home)}
    run = lambda *a: subprocess.run([sys.executable, "-I", str(copy / "scripts" / "tidy_context.py"), *a],
                                    capture_output=True, text=True, env=env, cwd=str(tmp_path), timeout=60)
    done = run("status")
    out = json.loads(done.stdout)
    assert done.returncode == 0 and out["ok"] and out["build"].startswith("tidy-context ") and out["home"] == str(home)
    done = run("offer", "--tokens", "150000", "--session", "x")
    assert done.returncode == 0 and "Starting point" in json.loads(done.stdout)["text"]


def test_no_credentials_or_private_names_in_repo():
    from_core = ROOT / "core"
    sys.path.insert(0, str(from_core))
    from tidy_context_core import secrets_scan
    skip = {".git", ".venv", "__pycache__", ".pytest_cache"}
    for path in ROOT.rglob("*"):
        if path.is_file() and not (set(path.relative_to(ROOT).parts) & skip) and path.suffix in {".md", ".py", ".json", ".yaml", ".yml", ".txt", ""}:
            if path.name in {"test_core.py", "secrets_scan.py"}:
                continue  # the tests and the scanner contain deliberate fake patterns
            hits = secrets_scan.scan(path.read_text(encoding="utf-8", errors="replace"))
            assert not hits, f"{path.relative_to(ROOT)}: {hits}"


def test_skill_main_text_names_no_saving_amount():
    # 0.2.2: the measured values live in references/measures.md only; the text an agent reads must not
    # contain a saving figure it could repeat to the user as a promise
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for figure in ("24 %", "33 %", "71 %", "63 %", "36 %", "7,552", "878 tokens", "136,469", "2,064", "12,744", "2,760", "6,940"):
        assert figure not in text, figure
    assert "Never name an amount of saving" in text
    measures = (SKILL / "references" / "measures.md").read_text(encoding="utf-8")
    assert "7,552" in measures and "minus 24 %" in measures  # the values were moved, not dropped


def test_skill_states_threshold_python_name_and_transcript_rule():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "120,000 prompt tokens or 90 messages" in text and "Only the value that `offer` prints" in text
    assert "Windows usually\nuses `python`" in text and "try the other\nname" in text
    assert "always `--transcript <file>`" in text and "Use `--tokens` only when no transcript file exists" in text
    assert "one run,\nnot a promise" in text  # cost rule
    # the examples must not carry a ready-made token number that an agent could copy
    for line in text.splitlines():
        if "scripts/tidy_context.py" in line and ("--tokens" in line or "--transcript" in line):
            assert not re.search(r"--tokens \d", line), line


def test_tip_texts_contain_no_saving_figure():
    import json
    for lang in ("en", "de"):
        pack = json.loads((ROOT / "core" / "tidy_context_core" / "texts" / f"{lang}.json").read_text(encoding="utf-8"))
        for key, value in pack.items():
            if isinstance(value, str):
                assert not re.search(r"\d+\s?%", value), (lang, key)


def test_readmes_have_install_sections_and_condition_for_the_90_percent_figure():
    for name, headings in (
        ("README.md", ("## Install: Claude Desktop", "## Install: Claude Code on Windows", "## Install: Hermes")),
        ("README.de.md", ("## Installation: Claude Desktop", "## Installation: Claude Code unter Windows", "## Installation: Hermes")),
    ):
        text = (ROOT / name).read_text(encoding="utf-8")
        for heading in headings:
            assert heading in text, (name, heading)
        for line in text.splitlines():
            if re.search(r"(Up to|Bis zu) 90\s?%", line):
                # the condition stands in the same sentence (legal review N2)
                assert ("replaced by a short version" in line) or ("durch eine kurze Fassung ersetzt" in line), line
