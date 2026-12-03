"""Tests of the host-independent core (standard library only, run with pytest or unittest discovery)."""

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))

from tidy_context_core import finish as finish_mod  # noqa: E402
from tidy_context_core import measure, offer, policy, secrets_scan, texts, validate  # noqa: E402
from tidy_context_core.settings import Settings  # noqa: E402
from tidy_context_core.store import JsonFileBackend, latest_handover  # noqa: E402
from tidy_context_core.tracker import Tracker  # noqa: E402
from tidy_context_core.version import BUILD, __version__  # noqa: E402

GOOD = """# Handover
## Starting point
Measured: about 120,000 tokens on 2026-12-02. We are building a thing for the customer and it works.
## Decisions
Use the standard library only because it keeps the install trivial.
## Open points
Nothing blocking at the moment, the review is pending.
## Next steps
1. Run the tests. 2. Write the README.
## Pitfalls
The state file must be written atomically.
"""


def settings(**kw):
    return Settings.from_mapping(kw)


# ---- settings ------------------------------------------------------------------------------
def test_defaults_and_bad_values_fall_back():
    s = settings(mode="nonsense", threshold_tokens="abc", threshold_fraction=9, language="fr")
    assert s.mode == "offer" and s.threshold_tokens is None and s.threshold_fraction == 0.6 and s.language == "en"
    assert s.required_sections == texts.pack("en")["required_sections"]


def test_language_de_sections():
    assert settings(language="de").required_sections[0] == "Ausgangslage"


def test_both_language_packs_have_same_keys():
    assert set(texts.pack("de")) == set(texts.pack("en"))


# ---- measuring -----------------------------------------------------------------------------
def test_prompt_tokens_variants():
    assert measure.prompt_tokens_from_usage({"prompt_tokens": 1234}) == 1234
    assert measure.prompt_tokens_from_usage({"input_tokens": 10, "cache_read_tokens": 90, "cache_write_tokens": 5}) == 105
    assert measure.prompt_tokens_from_usage({"input_tokens": 1, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 9}) == 110
    assert measure.prompt_tokens_from_usage({}) is None and measure.prompt_tokens_from_usage("x") is None


def _transcript(tmp_path, lines):
    p = tmp_path / "t.jsonl"
    p.write_text("\n".join(json.dumps(x) if not isinstance(x, str) else x for x in lines) + "\n", encoding="utf-8")
    return p


def test_transcript_uses_last_main_chain_usage(tmp_path):
    p = _transcript(tmp_path, [
        {"type": "assistant", "sessionId": "s1", "message": {"role": "assistant", "model": "m", "usage": {"input_tokens": 3, "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 50, "output_tokens": 7}}},
        {"type": "user", "message": {"role": "user", "content": "hi"}},
        {"type": "assistant", "isSidechain": True, "message": {"role": "assistant", "usage": {"input_tokens": 999999}}},
        "not json",
    ])
    found = measure.measure_transcript(p)
    assert found and found.tokens == 1053 and found.output_tokens == 7 and found.session_id == "s1"


def test_transcript_without_usage_is_none(tmp_path):
    assert measure.measure_transcript(_transcript(tmp_path, [{"type": "user", "message": {"role": "user"}}])) is None


def test_transcript_large_file_tail_read(tmp_path):
    filler = {"type": "user", "message": {"role": "user", "content": "x" * 1000}}
    lines = [{"type": "assistant", "message": {"role": "assistant", "usage": {"input_tokens": 777}}}]
    lines += [filler] * 6000  # about 6 MB: the usage entry lies outside the 4 MB tail window
    found = measure.measure_transcript(_transcript(tmp_path, lines))
    assert found and found.tokens == 777


# ---- policy --------------------------------------------------------------------------------
def tracker(tmp_path=None):
    return Tracker(store=JsonFileBackend(tmp_path / "state.json") if tmp_path else None)


def test_human_surfaces_only():
    s = settings()
    for surface in ("cli", "tui", "desktop", "slack", "telegram", "discord", "whatever-new"):
        assert policy.eligible(s, surface) is None
    for surface in ("cron", "kanban", "api_server", "subagent", "webhook", "acp", ""):
        assert policy.eligible(s, surface)
    assert policy.eligible(settings(surfaces=["desktop"]), "cli")
    assert policy.eligible(settings(disabled_surfaces=["slack"]), "slack")


def test_below_threshold_no_offer():
    t = tracker()
    st = t.touch("a")
    st.tokens, st.token_source = 50_000, "usage"
    d = policy.evaluate(settings(), t, "a", surface="cli")
    assert d.action == "none" and d.reason == "below_threshold"


def test_offer_at_threshold_then_once_per_cycle():
    t = tracker()
    st = t.touch("a")
    st.tokens, st.token_source = 130_000, "usage"
    first = policy.evaluate(settings(), t, "a", surface="cli")
    assert first.action == "offer" and first.trigger == "tokens" and first.offers == 1
    again = policy.evaluate(settings(), t, "a", surface="cli")
    assert again.action == "none" and again.reason == "already_offered_this_cycle"


def test_threshold_from_compression_point():
    cp = policy.compression_point({"compression": {"threshold": 0.5}}, 200_000)
    assert cp == 150_000  # small windows are raised to 0.75
    assert policy.compression_point({"compression": {"threshold": 0.5, "threshold_tokens": 100_000}}, 1_000_000) == 100_000
    assert policy.compression_point({"compression": {"enabled": False}}, 200_000) is None
    assert policy.threshold_tokens(settings(), 150_000) == (90_000, "compaction_point")
    assert policy.threshold_tokens(settings(threshold_tokens=70_000), 150_000) == (70_000, "setting")


def test_message_count_trigger():
    t = tracker()
    st = t.touch("a")
    st.tokens, st.token_source, st.messages = 1000, "usage", 95
    assert policy.evaluate(settings(), t, "a", surface="cli").trigger == "messages"


def test_estimate_when_unmeasured():
    t = tracker()
    d = policy.evaluate(settings(threshold_tokens=45_000), t, "a", surface="cli", history=["x" * 40_000], user_message="")
    assert d.token_source == "estimate" and 50_000 <= d.tokens <= 50_010 and d.action == "offer"


def test_log_mode_only_logs():
    t = tracker()
    st = t.touch("a")
    st.tokens, st.token_source = 200_000, "usage"
    d = policy.evaluate(settings(mode="log"), t, "a", surface="cli")
    assert d.action == "would_offer"
    assert t.chain("a")["offers"] == 0


def test_off_mode():
    assert policy.evaluate(settings(mode="off"), tracker(), "a", surface="cli").action == "none"


def test_max_offers_per_chain_and_rearm():
    t = tracker()
    s = settings(max_offers_per_chain=2)
    st = t.touch("a")
    st.tokens, st.token_source = 200_000, "usage"
    assert policy.evaluate(s, t, "a", surface="cli").action == "offer"
    t.rearm_after_compaction("b", "a", 190_000)  # compaction: new session id, same chain
    assert t.get("b").chain == "a"
    assert policy.evaluate(s, t, "b", surface="cli").action == "offer"
    t.rearm_after_compaction("c", "b", 190_000)
    d = policy.evaluate(s, t, "c", surface="cli")
    assert d.action == "suppressed" and d.reason == "max_offers"


def test_no_offer_after_handover():
    t = tracker()
    st = t.touch("a")
    st.tokens, st.token_source = 200_000, "usage"
    t.mark_handed_over("a")
    d = policy.evaluate(settings(), t, "a", surface="cli")
    assert d.action == "suppressed" and d.reason == "handed_over"


def test_state_survives_restart(tmp_path):
    t1 = tracker(tmp_path)
    st = t1.touch("a")
    st.tokens, st.token_source = 200_000, "usage"
    assert policy.evaluate(settings(), t1, "a", surface="cli").action == "offer"
    t2 = tracker(tmp_path)  # new process
    assert t2.get("a").cycle_offered and t2.get("a").tokens == 200_000
    assert policy.evaluate(settings(), t2, "a", surface="cli").action == "none"


def test_broken_state_file_is_tolerated(tmp_path):
    (tmp_path / "state.json").write_text("{not json", encoding="utf-8")
    t = tracker(tmp_path)
    assert t.get("a").tokens == 0


# ---- offer text ----------------------------------------------------------------------------
def _offer_decision():
    t = tracker()
    st = t.touch("a")
    st.tokens, st.token_source = 123_456, "usage"
    return policy.evaluate(settings(), t, "a", surface="cli")


@pytest.mark.parametrize("lang", ["en", "de"])
@pytest.mark.parametrize("mode", ["tool", "cli"])
def test_offer_text_complete(lang, mode, tmp_path):
    s = settings(language=lang)
    text = offer.build_offer(s, _offer_decision(), handover_dir=tmp_path, finish_mode=mode, cli_command="tidy-context")
    assert "{" not in text.replace("{limit_note}", "")  # no unreplaced placeholder
    for section in s.required_sections:
        assert "## " + section in text
    assert str(tmp_path) in text
    assert ("tidy_context_finish" in text) == (mode == "tool")
    assert "123" in text


@pytest.mark.parametrize("lang", ["en", "de"])
def test_tip_puts_compaction_first_and_promises_no_number(lang, tmp_path):
    s = settings(language=lang)
    generic = offer.build_offer(s, _offer_decision(), handover_dir=tmp_path, finish_mode="cli")
    assert "/compress" in generic and "/compact" in generic  # generic hint names the tools' own commands
    assert generic.index("/compact") < generic.index("## ")  # compaction comes before the handover add-on
    assert "%" not in generic  # the tip never states a saving amount
    named = offer.build_offer(s, _offer_decision(), handover_dir=tmp_path, finish_mode="cli", compact_command="/compact keep X")
    assert "/compact keep X" in named and "Hermes: /compress" not in named


def test_custom_instruction_and_unknown_placeholder(tmp_path):
    s = settings(instruction="Hello {tokens} {nope}")
    assert offer.build_offer(s, _offer_decision(), handover_dir=tmp_path) == "Hello 123,456 {nope}"


# ---- validate ------------------------------------------------------------------------------
def test_good_file_passes(tmp_path):
    f = tmp_path / "a.md"
    f.write_text(GOOD, encoding="utf-8")
    r = validate.check_file(settings(), f, tmp_path)
    assert r["ok"] and r["path"] == str(f.resolve())


def test_german_umlaut_tolerance(tmp_path):
    f = tmp_path / "a.md"
    body = GOOD.replace("Starting point", "Ausgangslage").replace("Decisions", "Entscheidungen").replace("Open points", "Offene Punkte").replace("Next steps", "Naechste Schritte").replace("Pitfalls", "Stolpersteine")
    f.write_text(body, encoding="utf-8")
    assert validate.check_file(settings(language="de"), f, tmp_path)["ok"]


def test_missing_heading_reported(tmp_path):
    f = tmp_path / "a.md"
    f.write_text(GOOD.replace("## Pitfalls", "Pitfalls"), encoding="utf-8")
    r = validate.check_file(settings(), f, tmp_path)
    assert not r["ok"] and r["missing"] == ["Pitfalls"]


def test_path_escape_rejected(tmp_path):
    outside = tmp_path.parent / "outside.md"
    outside.write_text(GOOD, encoding="utf-8")
    base = tmp_path / "h"
    base.mkdir()
    assert not validate.check_file(settings(), outside, base)["ok"]
    assert not validate.check_file(settings(), "../outside.md", base)["ok"]
    link = base / "link.md"
    link.symlink_to(outside)
    assert not validate.check_file(settings(), link, base)["ok"]


def test_wrong_suffix_missing_short_large(tmp_path):
    (tmp_path / "a.txt").write_text(GOOD, encoding="utf-8")
    assert not validate.check_file(settings(), tmp_path / "a.txt", tmp_path)["ok"]
    assert not validate.check_file(settings(), tmp_path / "none.md", tmp_path)["ok"]
    (tmp_path / "s.md").write_text("## x", encoding="utf-8")
    assert "short" in validate.check_file(settings(), tmp_path / "s.md", tmp_path)["error"]
    (tmp_path / "l.md").write_text(GOOD * 5, encoding="utf-8")
    assert "large" in validate.check_file(settings(max_file_bytes=1000), tmp_path / "l.md", tmp_path)["error"]


FAKE_KEYS = {
    "private-key-block": "-----BEGIN OPENSSH PRIVATE KEY-----",
    "aws-access-key": "AKIAABCDEFGHIJKLMNOP",
    "slack-token": "xoxb-1234567890-abcdefghij",
    "github-token": "ghp_" + "a" * 36,
    "anthropic-key": "sk-ant-" + "a1" * 15,
    "url-with-password": "https://user:hunter2pw@example.org/x",
    "assigned-secret": "password = Sup3rGeheim99",
}


@pytest.mark.parametrize("name", sorted(FAKE_KEYS))
def test_secret_patterns_detect(name):
    hits = secrets_scan.scan("harmless line\n" + FAKE_KEYS[name] + "\n")
    assert (name, 2) in hits or any(h[1] == 2 for h in hits)


def test_secret_in_file_blocks_and_value_never_echoed(tmp_path):
    f = tmp_path / "a.md"
    f.write_text(GOOD + "\ntoken: abcd1234efgh5678\n", encoding="utf-8")
    r = validate.check_file(settings(), f, tmp_path)
    assert not r["ok"] and "abcd1234efgh5678" not in json.dumps(r)


def test_normal_text_has_no_false_positive():
    assert secrets_scan.scan(GOOD) == []
    assert secrets_scan.scan("The token budget is high. Passwords are stored in the vault.") == []


def test_bad_custom_pattern_does_not_disable_scan():
    assert secrets_scan.scan("AKIAABCDEFGHIJKLMNOP", extra=["("])


# ---- finish --------------------------------------------------------------------------------
def test_finish_ok_idempotent_and_stops_offers(tmp_path):
    (tmp_path / "h").mkdir()
    f = tmp_path / "h" / "a.md"
    f.write_text(GOOD, encoding="utf-8")
    t = tracker(tmp_path)
    kw = dict(file_path=str(f), topic="Thing", summary="Built the core.", handover_dir=tmp_path / "h", tracker=t, session_id="a")
    r = finish_mod.finish(settings(), **kw)
    assert r["ok"] and str(f.resolve()) in r["continuation_message"] and "Thing" in r["continuation_message"]
    again = finish_mod.finish(settings(), **kw)
    assert again["ok"] and again["already_done"]
    st = t.get("a")
    st.tokens, st.token_source = 300_000, "usage"
    st.cycle_offered = False
    assert policy.evaluate(settings(), t, "a", surface="cli").reason == "handed_over"


def test_finish_refuses_bad_inputs(tmp_path):
    f = tmp_path / "a.md"
    f.write_text(GOOD, encoding="utf-8")
    base = dict(handover_dir=tmp_path)
    assert not finish_mod.finish(settings(), file_path=str(f), topic="", summary="x", **base)["ok"]
    assert not finish_mod.finish(settings(), file_path=str(f), topic="t", summary="api_key = AbCdEf123456789", **base)["ok"]
    assert not finish_mod.finish(settings(), file_path="/etc/passwd", topic="t", summary="s", **base)["ok"]


def test_latest_handover(tmp_path):
    assert latest_handover(tmp_path) is None
    a, b = tmp_path / "a.md", tmp_path / "b.md"
    a.write_text("x")
    time.sleep(0.02)
    b.write_text("y")
    assert latest_handover(tmp_path) == b


# ---- event log -----------------------------------------------------------------------------
def test_eventlog_rotates_and_never_raises(tmp_path):
    from tidy_context_core import eventlog
    eventlog.log_event(tmp_path / "e.log", "x", a=1)
    assert json.loads((tmp_path / "e.log").read_text().splitlines()[0])["v"] == __version__
    eventlog.log_event(tmp_path / "nodir" / "x" / "e.log", "x")
    eventlog.log_event(Path("/proc/forbidden/e.log"), "x")  # must not raise


# ---- CLI end to end ------------------------------------------------------------------------
def run_cli(home, *args):
    proc = subprocess.run([sys.executable, "-m", "tidy_context_core", "--home", str(home), *args],
                          cwd=str(ROOT / "core"), capture_output=True, text=True, timeout=60)
    return proc.returncode, json.loads(proc.stdout.strip().splitlines()[-1])


def test_cli_end_to_end(tmp_path):
    code, out = run_cli(tmp_path, "version")
    assert code == 0 and out["build"] == BUILD
    code, out = run_cli(tmp_path, "offer", "--tokens", "20000", "--session", "s")
    assert code == 1 and out["action"] == "none"
    code, out = run_cli(tmp_path, "offer", "--tokens", "150000", "--session", "s", "--lang", "de")
    assert code == 0 and out["action"] == "offer" and "Ausgangslage" in out["text"]
    code, out = run_cli(tmp_path, "offer", "--tokens", "150000", "--session", "s2", "--compact-command", "/compact keep Y")
    assert code == 0 and "/compact keep Y" in out["text"]
    code, out = run_cli(tmp_path, "offer", "--tokens", "150000", "--session", "s")
    assert code == 1 and out["reason"] == "already_offered_this_cycle"
    handover = tmp_path / "handovers" / "2026-12-02_x.md"
    handover.parent.mkdir(parents=True)
    handover.write_text(GOOD, encoding="utf-8")
    assert run_cli(tmp_path, "check", str(handover))[0] == 0
    code, out = run_cli(tmp_path, "finish", str(handover), "--topic", "T", "--summary", "S", "--session", "s")
    assert code == 0 and out["ok"]
    code, out = run_cli(tmp_path, "latest")
    assert code == 0 and out["path"] == str(handover)
    events = [json.loads(x) for x in (tmp_path / "events.log").read_text().splitlines()]
    assert {"offer", "finish"} <= {e["event"] for e in events} and all(e["v"] == __version__ for e in events)


def test_cli_errors_are_json(tmp_path):
    code, out = run_cli(tmp_path, "check", "/nonexistent.md")
    assert code == 1 and not out["ok"]
    code, out = run_cli(tmp_path, "measure")
    assert code == 1 and not out["ok"]


@pytest.mark.parametrize("command", ["measure", "offer"])
def test_cli_missing_transcript_is_a_clear_usage_error(tmp_path, command):
    missing = str(tmp_path / "gibt-es-nicht.jsonl")
    code, out = run_cli(tmp_path, command, "--transcript", missing)
    assert code == 2 and out["ok"] is False
    assert out["error"] == f"Transcript file not found: {missing}"
    assert "internal error" not in out["error"] and "FileNotFoundError" not in out["error"]
    code, out = run_cli(tmp_path, command, "--transcript", str(tmp_path))  # a folder is no transcript either
    assert code == 2 and out["error"].startswith("Transcript file not found")


def test_default_cli_command_uses_the_running_python_not_python3(monkeypatch, tmp_path):
    # 0.2.2: on Windows there is no python3; the offer text must name the interpreter that is running
    import sys
    from tidy_context_core import cli
    script = tmp_path / "tidy_context.py"
    script.write_text("")
    monkeypatch.setattr(sys, "argv", [str(script)])
    monkeypatch.setattr(sys, "executable", "/opt/py thon/python")
    assert cli._default_cli_command() == f'"/opt/py thon/python" {script}'
    monkeypatch.setattr(sys, "executable", "C:\\Python313\\python.exe")
    assert cli._default_cli_command().startswith("C:\\Python313\\python.exe ")
    monkeypatch.setattr(sys, "argv", ["-m"])
    assert cli._default_cli_command() == "C:\\Python313\\python.exe -m tidy_context_core"
