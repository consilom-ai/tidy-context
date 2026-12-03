# Changelog

## 0.2.3 (2026-12-03)

Catalog and metadata work for the Hermes plugin. No change to the tip logic. Version 0.2.2 was never published on
its own; it is part of this release (the next published version after 0.2.1).

- Plugin manifest: `manifest_version: 2`, `api_version: 1`, `license: MIT`, `homepage`, `tags`, `capabilities: []`
  and a `config_schema` with all 20 settings that the plugin reads (so Hermes validates them and the desktop app can
  show a form). `config_keys` is not set: the plugin reads no core section that needs it besides the read-only
  compression settings. Capabilities: none of the ids Hermes defines (tool override, LLM overrides, cards, platform
  actions) is used, so none is declared.
- Minimum Hermes: `requires_hermes` is now `>=0.22.3` (was `>=0.21.6`). The hook `post_compaction` is not known to
  Hermes v0.21.6 and v0.22.2 (the doctor of v0.21.6 reports it as unknown, the source of both has no such hook)
  and is known from v0.22.3 on.
- Data directory: `hermes_compat.data_dir()` uses Hermes' own helper `plugins.plugin_storage.plugin_data_dir` when
  present and builds the same path by hand otherwise (`<HERMES_HOME>/plugin-data/tidy-context`). Tests cover both
  ways and a deleted profile.
- READMEs: new section on exactly what is read, written and sent, the two parts (plugin, skill) named separately,
  uninstall steps, operating-system note, version and test status.
- Tests: `tests/test_hermes_manifest.py` (manifest against code: settings keys, defaults, hooks, version, data dir).

## 0.2.2 (not published separately, 2026-12-03)

Findings from the first runs in real tools (version 0.2.1: Claude Code on Linux and on Windows, Claude Desktop,
Hermes in the terminal and in the desktop app). Text, packaging and one small code fix. The effect of the new
texts on an agent's behaviour was not measured.

- Skill, Python name: the commands say `python3`; the new section "Run the script" tells the agent that
  Windows usually has `python` (`python3` there is often a Store placeholder, exit code 49) and to try the other
  name before saying Python is missing. The command line that the tip text names for `finish` now uses the
  Python that is running (`sys.executable`) instead of a fixed `python3` (code change in `cli.py`, tested).
- Skill, no saving figures: all percentages and token counts of the A/B tests moved out of `SKILL.md` into
  `references/measures.md`; the main text says never to name an amount and to offer a measurement instead.
  (In 5 of 5 Windows answers the agent had repeated the figures as a promise.) The tip texts and the READMEs were
  checked: the tip texts contain no figure; the README figures keep their conditions in the same sentence.
- Skill, threshold: one clear statement (120,000 prompt tokens or 90 messages by default; only the value that
  `offer` prints counts; no other threshold). Example commands no longer carry ready-made numbers
  (`--tokens 150000` was copied by an agent).
- Skill, measuring: in Claude Code always `--transcript` (also `offer --transcript`); `--tokens` only if no
  transcript file exists or in tools that have none.
- Skill, further small rules from the Linux test: on `action: none` say so and do not work around it; give the
  tip in at most three sentences in your own words, do not paste the instruction text.
- Skill, cost rule: states "one run, not a promise" when the numbers are cited.
- Skill and READMEs, habit 1: hint to check installed skills (each costs tokens in every chat).
- New `references/claude-desktop.md` (ZIP upload, cloud environment, no transcript measurement, no
  `/compact`); `references/claude-code.md` with a Windows section; `references/hermes.md` and `measures.md` document
  the behaviour after a compaction: a second tip is by design when the chat is still above the threshold (at
  most 2 per chain), and the number Hermes hands over after a compaction probably counts messages only (the source says so; it
  was lower than the size Hermes displayed in the test, the cause was not measured).
- New `tools/build_skill_zip.py` (standard library only): builds `tidy-context-skill-<version>.zip` with the
  folder `tidy-context` at the root from a git commit; reproducible (sorted, fixed timestamps and modes, fixed
  compression level), `--verify` compares byte for byte.
- READMEs (en/de): install sections for Claude Desktop (ZIP upload), Claude Code (Linux, macOS), Claude Code on
  Windows (PowerShell) and Hermes; compatibility and "tested so far" updated to the checks of 03.12.2026.
- Tests: 87 (12 new: ZIP layout, content, reproducibility, no figures in the skill text and tip texts, threshold
  and Python rules in the skill, README sections, CLI command, second tip after compaction).

## 0.2.1 (unreleased, 2026-12-02)

Renamed to tidy-context, wording of the claims, publisher data. No change in behaviour apart from the names.

- Name: package `tidy-context` (Python package `tidy_context_core`), plugin and skill `tidy-context`, tool
  `tidy_context_finish`, command line `tidy-context`, Hermes slash command `/tidy-context`, state folder
  `~/.tidy-context/` (`<HERMES_HOME>/plugin-data/tidy-context/`), environment variables `TIDY_CONTEXT_HOME` and
  `TIDY_CONTEXT_CONFIG`. Entries below this one are from earlier pre-releases and use the current names.
- README (en/de): one sentence on the up-to-90 % figure with its condition in the same sentence, a detail
  paragraph, both test cases marked as constructed, the counter-finding of the behaviour test (12,744 against
  2,760 tokens), both runs of the Hermes switch test including the run that lost all values, compatibility
  statement (tested: Hermes), publisher, liability, privacy and trademark notes, imprint link.
- Skill: compatibility statement, rule for the handover file (no credentials, no personal data of third parties,
  no customer data unless asked; the scan finds only known patterns, read the file before sharing it).
- `references/measures.md`: removed the unverifiable setup figures and references to unpublished documents.
- `docs/messungen.md`: row M9b (behaviour test) added; M8 marked as an arithmetic example.
- LICENSE, `pyproject.toml`, plugin and skill metadata: publisher consilom GmbH; `project.urls` with repository, issues and imprint.
- Repository address and imprint link (with trailing slash) entered in README (en/de), `pyproject.toml` and skill; privacy link points to the current page.
- Tests: 75.

## 0.2.0 (unreleased, 2026-12-02)

Focus changed: the package is about saving tokens and holds only what showed a saving in the short test.

- Skill, README (en/de), plugin metadata: token saving is the purpose. Four saving habits (lean standing
  texts, short package for sub-agents, compact on purpose, the tool's own switches with care) and one cost
  rule (no model switch mid-chat, no saving claimed). Every number names its source and limits.
- Handover file (check, finish, latest, tool `tidy_context_finish`): kept as a safeguard, not a saving.
  Compaction loses details; the file keeps them on a deliberate restart. No token number is claimed for it.
- Tip text (en/de): when a chat grows long, the agent first suggests the tool's own compaction with a focus;
  the handover question follows only on a topic change. New `offer --compact-command`; the Hermes plugin
  names `/compress <focus>`.

## 0.1.2 (unreleased, 2026-12-02)

Results of the short A/B tests (claude-haiku-5-5, one or two runs per habit). No code changes.

- Skill: the habit list keeps the 6 habits that passed (handover file check, no model switch mid-chat, lean
  standing text, short package for sub-agents, the tool's own switches, built-in compaction), each with its
  measured value. Dropped after the test: early handover as a saving, targeted reading, no screenshots,
  progress file, script instead of model run (values in the appendix of `references/measures.md`).
- Skill: warns that Hermes masks lines like `NAME = value` when it compacts.
- New `docs/messungen.md` with one line per test.

## 0.1.1 (unreleased, 2026-12-02)

Fixes from the first review round.

- CLI: a missing or non-file `--transcript` now gives `Transcript file not found: <path>` with exit code 2
  (usage error) instead of `internal error: FileNotFoundError`; documented in SKILL.md, tested.
- Skill: habit 8 no longer joins two separate measurements (55 % characters in rule files; 31 % bytes and about
  4,900 tokens per call in a sub-agent test); each is stated alone with its limit.

## 0.1.0 (unreleased, 2026-12-02)

First version.

- Core (`core/tidy_context_core`, Python standard library only): measure the prompt size (usage block,
  Claude Code transcript, character estimate as the last resort), decide when to offer, build the offer
  text (en/de), check the handover file (headings, size, credential scan), record it, build the
  continuation text. Command line `tidy-context` with the commands version, status, measure, offer,
  check, finish, latest.
- Skill `skills/tidy-context` (SKILL.md, references per tool, script that runs the bundled core copy).
- Hermes plugin `hermes/tidy-context`: hooks pre_llm_call, post_api_request, post_compaction, tool
  `tidy_context_finish`, slash command `/tidy-context` (status, latest, switches). Works on every human surface,
  never in cron, kanban or sub-agent runs. Sends nothing anywhere.
- Checksum test: the core copies inside the connectors are byte-identical to `core/` (`tools/vendor.py`).
- Tested: unit tests; Hermes plugin validation; scratch run with a real Hermes 0.23.5 against a fake
  local endpoint (see `docs/belege-s3.md`).
- Not tested yet: real model behaviour, Hermes desktop, Claude Code, Codex, token savings of the habits.
