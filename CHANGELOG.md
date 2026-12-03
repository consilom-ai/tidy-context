# Changelog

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
