"""Manifest and data directory of the Hermes plugin (no Hermes needed, standard library only)."""

import dataclasses
import re
import sys
import types
from pathlib import Path

import pytest

import test_hermes_adapter as base  # loads the plugin package once

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (ROOT / "hermes" / "tidy-context" / "plugin.yaml").read_text(encoding="utf-8")
compat = sys.modules[base.NAME + ".hermes_compat"]
settings_mod = sys.modules[base.NAME + ".tidy_context_core.settings"]


def top_level(key):
    match = re.search(rf"^{key}: *(.+)$", MANIFEST, re.M)
    return match.group(1).strip().strip('"') if match else None


def schema_keys():
    block = MANIFEST.split("\nconfig_schema:\n", 1)[1]
    return re.findall(r"^  ([a-z_]+):$", block, re.M)


def test_config_schema_matches_settings_keys():
    # Settings has extra_secret_patterns (config key secret_patterns) and no field for the surfaces' sibling name.
    fields = {f.name for f in dataclasses.fields(settings_mod.Settings)}
    fields.discard("extra_secret_patterns")
    fields.add("secret_patterns")
    assert set(schema_keys()) == fields
    assert len(schema_keys()) == len(set(schema_keys()))


def test_config_schema_defaults_match_code():
    defaults = settings_mod.Settings()
    block = MANIFEST.split("\nconfig_schema:\n", 1)[1]
    for key, value in (("mode", defaults.mode), ("language", defaults.language),
                       ("threshold_fraction", defaults.threshold_fraction),
                       ("fallback_threshold_tokens", defaults.fallback_threshold_tokens),
                       ("threshold_messages", defaults.threshold_messages),
                       ("max_offers_per_chain", defaults.max_offers_per_chain),
                       ("estimate_overhead_tokens", defaults.estimate_overhead_tokens),
                       ("max_file_bytes", defaults.max_file_bytes),
                       ("min_file_chars", defaults.min_file_chars)):
        entry = re.search(rf"^  {key}:\n((?:    .+\n)+)", block, re.M).group(1)
        assert f"default: {value}\n" in entry, key


def test_manifest_version_license_and_minimum_hermes():
    assert top_level("version") == base.plugin.__version__
    assert top_level("license") == "MIT"
    assert top_level("manifest_version") == "2"
    assert top_level("requires_hermes") == f">={compat.MIN_HERMES}"
    assert top_level("capabilities") == "[]"
    assert (ROOT / "LICENSE").is_file()


def test_manifest_hooks_match_registration(tmp_path):
    ctx = base.FakeCtx({"log_file": str(tmp_path / "e.log")})
    base.plugin.register(ctx)
    declared = set(re.findall(r"^  - (pre_llm_call|post_api_request|post_compaction)$", MANIFEST, re.M))
    assert declared == set(ctx.hooks)


def test_data_dir_without_hermes_helper_follows_hermes_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.delitem(sys.modules, "plugins.plugin_storage", raising=False)
    monkeypatch.setitem(sys.modules, "plugins", None)  # import of plugins.plugin_storage fails
    assert compat.data_dir() == tmp_path / "plugin-data" / "tidy-context"


def test_data_dir_uses_hermes_helper_when_present(tmp_path, monkeypatch):
    seen = []
    pkg = types.ModuleType("plugins")
    pkg.__path__ = []
    mod = types.ModuleType("plugins.plugin_storage")

    def plugin_data_dir(name):
        seen.append(name)
        return tmp_path / "from-helper" / name

    mod.plugin_data_dir = plugin_data_dir
    monkeypatch.setitem(sys.modules, "plugins", pkg)
    monkeypatch.setitem(sys.modules, "plugins.plugin_storage", mod)
    assert compat.data_dir() == tmp_path / "from-helper" / "tidy-context"
    assert seen == ["tidy-context"]


def test_deleted_profile_does_not_break_hooks(tmp_path, monkeypatch):
    pkg = types.ModuleType("plugins")
    pkg.__path__ = []
    mod = types.ModuleType("plugins.plugin_storage")

    def plugin_data_dir(name):
        raise FileNotFoundError("profile deleted")

    mod.plugin_data_dir = plugin_data_dir
    monkeypatch.setitem(sys.modules, "plugins", pkg)
    monkeypatch.setitem(sys.modules, "plugins.plugin_storage", mod)
    ctx = base.FakeCtx({})  # no log_file: the log path comes from data_dir()
    adapter = base.HermesAdapter(ctx, session_env=lambda n, d="": d, config_reader=lambda: {})
    adapter.on_post_api_request(session_id="s", usage=base.usage(130_000), platform="cli", context_length=200_000)
    assert adapter.on_pre_llm_call(session_id="s", platform="cli", user_message="hi", conversation_history=[]) is None
    adapter.on_post_compaction(session_id="s", old_session_id="", after_tokens=1000)
