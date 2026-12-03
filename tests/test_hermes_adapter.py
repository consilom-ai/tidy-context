"""Tests of the Hermes adapter with a fake plugin context (no Hermes needed)."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "hermes" / "tidy-context"
NAME = "tidy_context_plugin"

if NAME not in sys.modules:
    spec = importlib.util.spec_from_file_location(NAME, PLUGIN / "__init__.py", submodule_search_locations=[str(PLUGIN)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[NAME] = module
    spec.loader.exec_module(module)

plugin = sys.modules[NAME]
adapter_mod = sys.modules[NAME + ".adapter"]
HermesAdapter = adapter_mod.HermesAdapter

GOOD = """## Starting point
Measured: about 150,000 tokens. We built the adapter and it passes its tests, which is a fine place to stop.
## Decisions
Standard library only, because the plugin must work from a plain folder.
## Open points
The desktop test is a separate release step.
## Next steps
1. Read this file. 2. Run the tests.
## Pitfalls
Never start the live gateway from a test.
"""


class FakeStore:
    def __init__(self):
        self.data = {}

    def get(self, key, default=None):
        return json.loads(json.dumps(self.data.get(key, default)))

    def set(self, key, value):
        self.data[key] = json.loads(json.dumps(value))


class FakeCtx:
    def __init__(self, settings=None, with_command=True):
        self.settings = settings or {}
        self.state = FakeStore()
        self.hooks, self.tools, self.commands = {}, {}, {}
        self._with_command = with_command

    def get_config(self, key, default=None):
        return self.settings.get(key, default)

    def register_hook(self, name, cb, **_):
        self.hooks.setdefault(name, []).append(cb)

    def register_tool(self, **kw):
        self.tools[kw["name"]] = kw

    def register_command(self, name, handler, description="", args_hint="", **_):
        if not self._with_command:
            raise AttributeError("no commands in this Hermes")
        self.commands[name] = handler

    def in_delegated_child(self, **_):
        return False

    def fork_origin(self):
        return ""


def make(tmp_path, settings=None, config=None, env=None):
    base = {"handover_dir": str(tmp_path / "h"), "log_file": str(tmp_path / "events.log")}
    base.update(settings or {})
    ctx = FakeCtx(base)
    environment = env or {}
    adapter = HermesAdapter(ctx, session_env=lambda n, d="": environment.get(n, d),
                            config_reader=lambda: config if config is not None else {"compression": {"threshold": 0.5}})
    (tmp_path / "h").mkdir(exist_ok=True)
    return ctx, adapter


def usage(n):
    return {"input_tokens": n, "output_tokens": 50, "cache_read_tokens": 0, "cache_write_tokens": 0}


def test_register_wires_hooks_tool_command(tmp_path):
    ctx = FakeCtx({"log_file": str(tmp_path / "e.log")})
    plugin.register(ctx)
    assert set(ctx.hooks) == {"pre_llm_call", "post_api_request", "post_compaction"}
    assert "tidy_context_finish" in ctx.tools and "tidy-context" in ctx.commands


def test_register_survives_missing_command_api(tmp_path):
    ctx = FakeCtx({"log_file": str(tmp_path / "e.log")}, with_command=False)
    plugin.register(ctx)
    assert "tidy_context_finish" in ctx.tools


@pytest.mark.parametrize("surface", ["cli", "tui", "desktop", "slack", "telegram"])
def test_offer_on_every_human_surface(tmp_path, surface):
    ctx, ad = make(tmp_path)
    ad.on_post_api_request(session_id="s", usage=usage(130_000), platform=surface, context_length=200_000, message_count=10)
    out = ad.on_pre_llm_call(session_id="s", platform=surface, user_message="hi", conversation_history=[])
    assert out and "tidy_context_finish" in out["context"] and str(tmp_path / "h") in out["context"]
    assert "/compress <focus>" in out["context"]  # 0.2.0: the tip names Hermes' own compaction first


def test_plugin_metadata_is_about_token_saving():
    meta = (ROOT / "hermes" / "tidy-context" / "plugin.yaml").read_text(encoding="utf-8")
    assert f'version: "{plugin.__version__}"' in meta
    assert "Token saving" in meta and "/compress" in meta and "safeguard" in meta and "not a saving" in meta


def test_threshold_follows_host_compaction_point(tmp_path):
    # 200k window, threshold 0.5 -> raised to 0.75 -> compaction at 150k -> offer at 60% = 90k
    ctx, ad = make(tmp_path)
    ad.on_post_api_request(session_id="s", usage=usage(80_000), platform="cli", context_length=200_000)
    assert ad.on_pre_llm_call(session_id="s", platform="cli", user_message="", conversation_history=[]) is None
    ad.on_post_api_request(session_id="s", usage=usage(95_000), platform="cli", context_length=200_000)
    assert ad.on_pre_llm_call(session_id="s", platform="cli", user_message="", conversation_history=[])


def test_no_offer_for_background_runs(tmp_path):
    for platform, env in (("cron", {}), ("kanban", {}), ("cli", {"HERMES_KANBAN_TASK": "t_1"}), ("slack", {"HERMES_CRON_SESSION": "1"})):
        ctx, ad = make(tmp_path, env=env)
        ad.on_post_api_request(session_id="s" + platform, usage=usage(190_000), platform=platform, context_length=200_000)
        assert ad.on_pre_llm_call(session_id="s" + platform, platform=platform, user_message="", conversation_history=[]) is None


def test_log_mode_does_not_inject(tmp_path):
    ctx, ad = make(tmp_path, {"mode": "log"})
    ad.on_post_api_request(session_id="s", usage=usage(190_000), platform="cli", context_length=200_000)
    assert ad.on_pre_llm_call(session_id="s", platform="cli", user_message="", conversation_history=[]) is None
    events = [json.loads(x)["event"] for x in (tmp_path / "events.log").read_text().splitlines()]
    assert "would_offer" in events and "offered" not in events
    assert not ad.is_available()


def test_off_mode(tmp_path):
    ctx, ad = make(tmp_path, {"mode": "off"})
    ad.on_post_api_request(session_id="s", usage=usage(190_000), platform="cli", context_length=200_000)
    assert ad.on_pre_llm_call(session_id="s", platform="cli", user_message="", conversation_history=[]) is None


def test_second_turn_gets_no_second_offer_and_compaction_rearms(tmp_path):
    ctx, ad = make(tmp_path)
    ad.on_post_api_request(session_id="a", usage=usage(150_000), platform="cli", context_length=200_000)
    assert ad.on_pre_llm_call(session_id="a", platform="cli", user_message="", conversation_history=[])
    assert ad.on_pre_llm_call(session_id="a", platform="cli", user_message="", conversation_history=[]) is None
    ad.on_post_compaction(session_id="b", old_session_id="a", after_tokens=60_000, before_tokens=150_000)
    assert ad.on_pre_llm_call(session_id="b", platform="cli", user_message="", conversation_history=[]) is None  # 60k < 90k
    ad.on_post_api_request(session_id="b", usage=usage(150_000), platform="cli", context_length=200_000)
    assert ad.on_pre_llm_call(session_id="b", platform="cli", user_message="", conversation_history=[])  # second offer of the chain
    ad.on_post_compaction(session_id="c", old_session_id="b", after_tokens=60_000)
    ad.on_post_api_request(session_id="c", usage=usage(150_000), platform="cli", context_length=200_000)
    assert ad.on_pre_llm_call(session_id="c", platform="cli", user_message="", conversation_history=[]) is None  # max 2 per chain


def test_hooks_never_raise(tmp_path):
    ctx, ad = make(tmp_path)
    ad.on_post_api_request(usage="garbage", session_id=None)
    ad.on_post_api_request(session_id="s", usage={"prompt_tokens": "x"})
    assert ad.on_pre_llm_call(session_id="s", platform=None, conversation_history=None) is None
    ad.on_post_compaction()


def test_tool_finish_flow(tmp_path):
    ctx, ad = make(tmp_path)
    f = tmp_path / "h" / "2026-12-02_x.md"
    f.write_text(GOOD, encoding="utf-8")
    out = json.loads(ad.handle_finish({"file_path": str(f), "topic": "Adapter", "opening_summary": "Built it."}, session_id="s"))
    assert out["ok"] and str(f) in out["continuation_message"]
    again = json.loads(ad.handle_finish({"file_path": str(f), "topic": "Adapter", "opening_summary": "Built it."}, session_id="s"))
    assert again["already_done"]
    # nothing was written except the log and the state
    assert sorted(p.name for p in (tmp_path / "h").iterdir()) == ["2026-12-02_x.md"]


def test_tool_finish_errors_are_honest(tmp_path):
    ctx, ad = make(tmp_path)
    bad = tmp_path / "h" / "bad.md"
    bad.write_text("## Starting point\n" + "x" * 300, encoding="utf-8")
    out = json.loads(ad.handle_finish({"file_path": str(bad), "topic": "t", "opening_summary": "s"}, session_id="s"))
    assert not out["ok"] and "Missing required headings" in out["error"]
    assert not json.loads(ad.handle_finish({}, session_id="s"))["ok"]
    assert not json.loads(ad.handle_finish({"file_path": "x", "topic": "t", "opening_summary": "s"}))["ok"]  # no session id


def test_command_status_and_latest(tmp_path):
    ctx, ad = make(tmp_path)
    assert "tidy-context" in ad.handle_command("")
    assert "No handover file" in ad.handle_command("latest")
    f = tmp_path / "h" / "a.md"
    f.write_text(GOOD, encoding="utf-8")
    assert ad.handle_command("latest") == str(f)
    ad.on_post_api_request(session_id="s", usage=usage(42_000), platform="cli")
    assert "42,000" in ad.handle_command("", session_id="s")


def test_command_switches_read_only(tmp_path):
    config = {"compression": {"threshold_tokens": 200000, "tail_mode": "lean"}}
    ctx, ad = make(tmp_path, config=config)
    report = ad.handle_command("switches")
    assert "threshold_tokens: 200000 (on)" in report
    assert "proactive_prune_tokens: None (off)" in report and "idle_compact_after_seconds: None (off)" in report
    assert "tail_mode: 'lean' (on)" in report and "only reads" in report
    assert config == {"compression": {"threshold_tokens": 200000, "tail_mode": "lean"}}  # untouched


def test_adapter_has_no_forbidden_dependencies():
    text = "".join(p.read_text(encoding="utf-8") for p in PLUGIN.glob("*.py"))
    for forbidden in ("slack", "kanban_create", "subprocess", "hermes send", "requests", "urllib", "socket"):
        assert forbidden not in text.lower().replace("hermes_kanban_task", ""), forbidden


def test_core_copies_are_identical_to_source():
    import subprocess
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "vendor.py"), "--check"], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout


def test_second_tip_right_after_compaction_when_still_above_a_low_threshold(tmp_path):
    # observed in the Hermes desktop test (03.12.2026, threshold 5,000, after_tokens 9,169): a compaction starts a
    # new cycle, so a chat that is still above the threshold gets the chain's second tip; a third is suppressed.
    # Documented as intended behaviour (references/hermes.md).
    ctx, ad = make(tmp_path, {"threshold_tokens": 5000})
    ad.on_post_api_request(session_id="a", usage=usage(28_000), platform="cli", context_length=200_000)
    assert ad.on_pre_llm_call(session_id="a", platform="cli", user_message="", conversation_history=[])
    ad.on_post_compaction(session_id="b", old_session_id="a", after_tokens=9_169, before_tokens=28_000)
    assert ad.tracker.get("b").token_source == "compaction"
    assert ad.on_pre_llm_call(session_id="b", platform="cli", user_message="", conversation_history=[])
    ad.on_post_compaction(session_id="c", old_session_id="b", after_tokens=9_169)
    assert ad.on_pre_llm_call(session_id="c", platform="cli", user_message="", conversation_history=[]) is None
