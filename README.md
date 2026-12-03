# tidy-context

Habits and a small helper that aim at fewer input tokens in long AI chats. The package holds only the
habits that showed a token reduction in a short A/B test, plus one cost rule, and gives the agent one plain
tip to compact the chat when it grows long.

Up to 90% fewer input tokens when long texts are replaced by a short version: in our short test, −88% for a padded rules file and −98% for a sub-agent task with a short brief instead of the full history.

About this sentence: short test by consilom, 02.12.2026, claude-haiku-5-5, one run per case, test harness.
Both cases were constructed. First, a rules file with built-in doublings (7,552 to 878 tokens; the doubling
was put in on purpose, so this measures deleting, not a habit). Second, a review task for a sub-agent that got
the whole history (121,126 characters) in one run and a 296-character brief in the other (136,469 to 2,064
tokens, the same 3 of 3 findings). In a behaviour test of the same series the sub-agent with the skill used
more tokens than the one without (12,744 against 2,760). The figures say nothing about cost, about a whole
session or about real files, where the effect is smaller; no figure is given for those. No saving is
promised for your use.

Compatibility: built for Hermes (plugin and skill) and for agents that can load a skill. Tested with
version 0.2.1 on 03.12.2026, one run each: Hermes 0.23.5 (terminal and desktop app), Claude Code on Linux and
on Windows, Claude Desktop (upload and one script run). Version 0.2.2 changed texts after those runs and was not
tested again with a model. Codex is untested.

Deutsche Fassung: [README.de.md](README.de.md). This is version 0.2.2 (changes: [CHANGELOG.md](CHANGELOG.md)).

## The 4 habits and 1 cost rule

Short tests by consilom on 02.12.2026 (claude-haiku-5-5, one to two runs per test, mostly a test harness
instead of a full session). They show that a mechanism works; they are neither a promise nor a forecast.
Tokens are not cost: price-weighted (an assumption based on list price ratios, factors in
`docs/messungen.md`) the reduction is in part clearly smaller or gone.

| Habit | Short test |
| --- | --- |
| Keep standing texts lean (system prompt, rule files). Check your skills: every installed skill costs tokens in every chat | arithmetic example: a sample file with built-in doublings, 7,552 to 878 tokens; measures deleting the doubling, not a habit; one run |
| Give sub-agents a short package, not the history | constructed contrast (whole history against a 296-character package): 136,469 against 2,064 tokens, same findings; in the behaviour test with the skill the sub-agent used more (12,744 against 2,760 tokens); one run each |
| Compact on purpose while one task goes on | next eight turns 24 % and 33 % fewer tokens, including the compaction call; test harness with a simulated compaction, not measured with the tool's own `/compress` or `/compact`; two runs |
| Use the tool's own saving switches, with care | real Hermes, deliberately low test values, two runs. Run 1: 71 % fewer tokens, but output about 2.2 times, run time about 4 times, price-weighted only about 4 % less. Run 2 (values written as `KEY_n = value`): 63 % fewer tokens, but all 6 values were lost, price-weighted 36 % more |
| Rule: do not switch the model mid-chat | the prompt cache is written anew; price-weighted the next turns cost about twice as much; no saving claimed, one run |

Limits: small sample, one model, mostly a test harness instead of a full agent session. Full values and
limits: `skills/tidy-context/references/measures.md` and `docs/messungen.md`. The test harness is not part of
this repository. Five other habits (early handover, targeted reading, no screenshots, progress file,
script instead of model run) were tested, did not pass and are not part of the package.

## What it does

- Skill (`skills/tidy-context/`): the habits above as instructions for the agent. The measured values are in
  `references/measures.md`; the agent is told not to quote them to you as a saving.
- Measures the prompt size (real usage numbers when the tool provides them, Claude Code transcripts, a
  character estimate only as a last resort).
- When a chat grows long: one tip per cycle to compact it now with the tool's own command (Hermes
  `/compress <focus>`, Claude Code `/compact <what to keep>`, Codex `/compact`). The user types it; nothing
  happens by itself.
- Hermes plugin: gives that tip automatically and lists Hermes' own saving switches (`/tidy-context switches`,
  read-only).
- Safeguard, not a saving: a handover file for a deliberate restart in a fresh chat. Compaction loses
  details; the file keeps them (five headings, a credential scan that reports pattern name and line, never
  the value). Offered only when the topic changes.
- Needs only Python 3.9+ (standard library). No account, no network, no model call of its own, no telemetry.

## What it does not do

- It does not compress your chat itself and does not change any config. It tells the agent and the user
  what to do.
- It does not promise a saving amount.
- The credential scan knows only its built-in patterns. It does not find personal data or business secrets.
- No Claude Code plugin or Codex hooks yet (planned, untested).

## Install

The skill is the folder `skills/tidy-context/`. Releases from 0.2.2 on carry it as a ready ZIP,
`tidy-context-skill-<version>.zip` (one folder `tidy-context` at the root, `SKILL.md` inside), on the
[Releases page](https://github.com/consilom-ai/tidy-context/releases). Build it yourself with
`python3 tools/build_skill_zip.py` (Windows: `python tools/build_skill_zip.py`); the script uses only the
standard library and writes `dist/tidy-context-skill-<version>.zip` from the committed state.
Which Python: `python3` on Linux and macOS, usually `python` on Windows (there `python3` is often only a
Microsoft Store placeholder that fails).

### Install: Claude Desktop

Claude Desktop takes skills only as a ZIP upload. Download `tidy-context-skill-<version>.zip`, then in the
app: Settings > Customize > Skills > add > upload skill. In the German app: Einstellungen > Anpassungen >
Skills > Hinzufügen > Skill hochladen (the German names were seen in the app; the English names are written
from the German ones and were not checked). The skill then runs in the provider's cloud environment: it can
run the script, but it cannot measure a chat from a transcript there (no transcript file); see
`skills/tidy-context/references/claude-desktop.md`.

### Install: Claude Code (Linux, macOS)

Copy the folder `skills/tidy-context/` (or unpack the ZIP) to `~/.claude/skills/tidy-context/` for all
projects or to `.claude/skills/tidy-context/` in one project. Claude Code loads it when the description
matches, or on request. In Claude Code the skill measures the chat from its transcript.

### Install: Claude Code on Windows (PowerShell)

```
$skills = "$env:USERPROFILE\.claude\skills"
New-Item -ItemType Directory -Force $skills | Out-Null
Expand-Archive -Path .\tidy-context-skill-0.2.2.zip -DestinationPath $skills
python "$skills\tidy-context\scripts\tidy_context.py" status
```

Use `python`, not `python3`. The skill text tells the agent to try the other name when one fails. These lines
were written from the documentation and not run on Windows by the authors; the earlier version 0.2.1 was
tried on Windows once (finding: `python3` missing, see CHANGELOG). Details:
`skills/tidy-context/references/claude-code.md`.

### Install: Hermes

Plugin (automatic tip) and skill. Terminal, in the profile where it should run:

```
hermes plugins install 'https://github.com/consilom-ai/tidy-context#hermes/tidy-context' --enable
```

To pin a version add `--ref <commit or tag>` (tested with a commit hash). In the desktop app the same
address goes into Capabilities > Plugins > Install from Git (from the Hermes documentation, not checked by
us). Or copy `hermes/tidy-context/` to `<HERMES_HOME>/plugins/tidy-context/` and run

```
hermes plugins enable tidy-context
hermes tools enable tidy-context --platform cli     # only needed for the optional handover tool
```

Details, settings, the `/tidy-context` command and what happens after a compaction (a second tip is
possible, by design): `skills/tidy-context/references/hermes.md`.

### Command line (from a checkout)

```
python3 -m pip install .            # or run without installing: PYTHONPATH=core python3 -m tidy_context_core status
tidy-context status
tidy-context measure --tokens <number the tool shows> --context-length <window of the model>
tidy-context offer --transcript <Claude Code transcript> --compact-command "/compact <what to keep>"
```

## Tested so far (02.12. and 03.12.2026)

- Unit tests (core, command line, skill folder, Hermes adapter with a fake plugin context).
- `hermes plugins validate` passes on Hermes 0.23.5 (version 0.1.0; the plugin interface has not changed since).
- Run in a real Hermes 0.23.5 (isolated home, local fake model endpoint) with version 0.1.0: measuring,
  offer on the second turn, tool call through Hermes' tool search, file check, status command. See
  `docs/belege-s3.md`.
- Short A/B tests of the habits (see the table above).
- 03.12.2026, version 0.2.1, one run per case, results in `skills/tidy-context/references/measures.md`: Hermes
  0.23.5 in the terminal and in the desktop app (tip once, measuring from real usage numbers); Claude Code on
  Linux (skill loaded by itself, transcript measured, tip given); Claude Code on Windows (`python3` missing,
  see CHANGELOG); Claude Desktop (ZIP upload accepted, script ran, no transcript measurement possible). In
  these runs the agent partly named saving amounts and thresholds that the tool does not state; version 0.2.2
  changes the skill text for that.
- Unit tests of 0.2.2 (including the ZIP build).

Not tested yet: version 0.2.2 with a real model (the text changes of 0.2.2 are untested in their effect on the
agent's behaviour), Codex.

## Layout

```
core/tidy_context_core/    the core, single source of truth
hermes/tidy-context/       Hermes plugin (contains a verified copy of the core)
skills/tidy-context/       agent skill (contains a verified copy of the core in scripts/)
tools/vendor.py           copies the core into the connectors; --check verifies byte identity
tools/build_skill_zip.py  builds the skill ZIP for Claude Desktop (reproducible, standard library only)
tests/                    unit tests and a fake model endpoint for offline adapter runs
```

## Development

```
python3 -m venv .venv && .venv/bin/pip install pytest
.venv/bin/python -m pytest -q tests
python3 tools/vendor.py        # after changing core/
python3 tools/build_skill_zip.py --verify dist/tidy-context-skill-<version>.zip   # rebuild and compare
```

## Publisher, license, liability

**Publisher:** consilom GmbH, Oberlehrer-Schmid-Weg 2, 82327 Tutzing. Imprint: https://www.consilom.com/impressum/.
License: MIT (LICENSE), © 2026 consilom GmbH. Questions and bugs as a GitHub issue, please without
credentials or chat contents. Privacy: https://www.consilom.com/datenschutz/ and the notices of GitHub.
Repository: https://github.com/consilom-ai/tidy-context

**Liability:** Use at your own risk. Free of charge and without warranty (see LICENSE). To the extent permitted
by law, consilom is liable only for intent and gross negligence; liability for injury to life, body or health,
under mandatory law and for fraudulently concealed defects remains unaffected. The credential scan finds only
known patterns, no personal data and no business secrets. Read a handover file before you pass it on or store it.

**Privacy:** The package sends nothing to consilom or third parties: no telemetry, no network calls, no model
call of its own. Your tool sends your chat to your model provider as before. Stored locally are token counts
and session ids; on a handover also the topic, a short summary and the handover file, which can contain
content from your chat, including personal data. Location: `~/.tidy-context/` or
`<HERMES_HOME>/plugin-data/tidy-context/`. You are responsible for it: do not put it into public repositories,
cloud folders or tickets; to delete, remove the folder.

**Trademarks:** Hermes Agent is a product of Nous Research, Inc.; Claude and Claude Code are products of
Anthropic; Codex and OpenAI are designations of OpenAI. The names belong to their owners and only describe the
environment of use. This package is an independent project of consilom and is not developed, reviewed,
endorsed or supported by the companies named.
