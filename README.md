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

Compatibility: built for Hermes (plugin and skill) and for agents that can load a skill. The Hermes plugin
needs Hermes 0.22.3 or newer (the hook `post_compaction` does not exist before; checked in the Hermes source of
v0.21.6, v0.22.2 and v0.22.3). Tested with version 0.2.1 on 03.12.2026, one run each: Hermes 0.23.5 (terminal and
desktop app), Claude Code on Linux and on Windows, Claude Desktop (upload and one script run). Versions 0.2.2 and
0.2.3 changed texts and metadata after those runs and were not tested again with a model. Codex is untested.
Operating systems: the plugin was run on Linux only; Windows and macOS are untested for the plugin. The skill
script was tried on Windows once (version 0.2.1, Claude Code); macOS is untested.

Deutsche Fassung: [README.de.md](README.de.md). This is version 0.2.3 (changes: [CHANGELOG.md](CHANGELOG.md)).

## Two parts, named separately

| Part | Where | What it is |
| --- | --- | --- |
| Hermes plugin | `hermes/tidy-context/` | Code that runs inside Hermes: 3 hooks, 1 tool, 1 slash command. Catalog entry and plugin manifest describe this part only |
| Agent skill | `skills/tidy-context/` | Instructions for an agent (Hermes, Claude Code, Claude Desktop) plus the script `scripts/tidy_context.py`, which the agent runs on request. Works without the plugin |

Both parts contain the same core (`core/tidy_context_core/`, copied byte-identical, checked by
`tools/vendor.py --check`).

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

## What it reads, writes and sends

Short version: nothing leaves your machine. Details, so you can check before you install. Everything below
can be read in this repository; the file names are the real ones, checked in an isolated Hermes home on
03.12.2026 (Hermes main and v0.22.3).

**Both parts**

- Network: none. No telemetry, no shell commands, no background processes, no stored credentials, no
  dependencies besides the Python standard library, no self-update code. Your tool sends your chat to your
  model provider as before; the package adds no recipient.
- It never writes to your tool's config. It does not compact anything itself.

**Hermes plugin** (`hermes/tidy-context/`)

- Hooks. `post_api_request`: reads the token usage numbers of the call, the model name, the surface and the
  message count (no message text). `pre_llm_call`: reads, in memory only, the current user message and the
  history to estimate their length when no real token numbers exist (nothing of it is stored); may return one
  instruction block as extra context for that turn (the tip; at most 2 per compaction chain; never in cron,
  kanban, delegated-child or forked runs; mode `off` and `log` return nothing). `post_compaction`: updates
  counters after Hermes compacted.
- Tool `tidy_context_finish` (only reaches the model after `hermes tools enable`, see below): reads one `.md`
  handover file below the handover folder (path check, symlinks to the outside refused, size limit) and scans it
  for credential patterns; it reports pattern name and line, never the value. The handover file itself is
  written by the agent with its own file tool, not by the plugin.
- Slash command `/tidy-context`: `status`, `latest` (path of the newest handover file) and `switches` (lists
  Hermes' own saving switches that are off).
- Reads outside its own data: the compression settings of Hermes' `config.yaml` (through Hermes' read-only
  reader), its own settings (`plugins.entries.tidy-context.settings`) and, only if you configure one,
  `instruction_file`.
- Writes, all below `<HERMES_HOME>` (so per profile), none in the plugin folder:
  - `plugin-data/tidy-context/events.log` (and `events.log.1`): JSON lines with time, build label, event name,
    session id, surface, token counts, thresholds and the path of a handover file; no message text; error
    lines carry the text of the error. Rotated once at 1 MB, not pruned by age. The same lines also go to the
    Python logger `tidy_context` at info level; where Hermes sends that is up to its logging setup (not
    checked by us).
  - `plugin-data/tidy-context/handovers/`: the handover files the agent writes (default folder, setting
    `handover_dir`). They can contain content from your chat, including personal data.
  - `plugin-data/agent-plugin-tidy-context-<hash>/state.json`: written through Hermes' plugin state. Per
    session: chain id, offer state, last token numbers, message count, context length; after a handover also
    topic and short summary. Entries not seen for 30 days are not loaded again and drop out at the next save.
    The folder name is chosen by Hermes.
  - These folders survive `hermes plugins remove` (tried: both folders were still there afterwards) and, according
    to the Hermes documentation, `hermes plugins update` (not tried by us). See Uninstall.

**Agent skill** (`skills/tidy-context/`)

- The agent reads `SKILL.md` and `references/`, and runs `scripts/tidy_context.py` (`status`, `measure`, `offer`,
  `check`, `finish`, `latest`, `version`) on request. No network.
- Reads: a transcript file whose path it is given (Claude Code: the `.jsonl` file of the chat below
  `~/.claude/projects/`; only the usage figures are evaluated), an optional `config.json` (`$TIDY_CONTEXT_CONFIG`
  or `~/.tidy-context/config.json`) and the handover file as above.
- Writes below `~/.tidy-context/` (or `$TIDY_CONTEXT_HOME`): `state.json` (the same per-session counters as
  above), `events.log`, `handovers/`.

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
Expand-Archive -Path .\tidy-context-skill-0.2.3.zip -DestinationPath $skills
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

The plugin needs Hermes 0.22.3 or newer. To pin a version add `--ref <commit or tag>` (tested with a commit
hash). In the desktop app the same
address goes into Capabilities > Plugins > Install from Git (from the Hermes documentation, not checked by
us). Or copy `hermes/tidy-context/` to `<HERMES_HOME>/plugins/tidy-context/` and run

```
hermes plugins enable tidy-context
hermes tools enable tidy-context --platform cli     # only needed for the optional handover tool
```

Details, settings, the `/tidy-context` command and what happens after a compaction (a second tip is
possible, by design): `skills/tidy-context/references/hermes.md`.

### Uninstall

Hermes plugin (tried in an isolated home on 03.12.2026):

```
hermes plugins disable tidy-context     # keeps the files, stops the hooks
hermes plugins remove tidy-context      # deletes the plugin folder
```

Hermes keeps the plugin's data on purpose (it survives `remove`; per the Hermes documentation also `update`). To delete it as well, remove
`<HERMES_HOME>/plugin-data/tidy-context/` and `<HERMES_HOME>/plugin-data/agent-plugin-tidy-context-*/` yourself
(read the handover files first if you still need them). Skill: delete the folder `tidy-context` from your skills
folder (`~/.claude/skills/` or `.claude/skills/`), and `~/.tidy-context/` if you used the script.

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
- 03.12.2026, version 0.2.3 (isolated Hermes homes, fake usage numbers, no model): `hermes plugins doctor` and
  `hermes plugins validate` pass on Hermes main; with Hermes v0.22.3 the plugin loads, registers 3 hooks and 1
  tool and writes its log under `plugin-data/tidy-context/`; with the floor lowered for a test, the doctor of v0.21.6 reports
  the unknown hook `post_compaction`, which is why the floor is 0.22.3. `plugin-data` follows `HERMES_HOME` and survives
  `hermes plugins remove`.
- 03.12.2026, version 0.2.1, one run per case, results in `skills/tidy-context/references/measures.md`: Hermes
  0.23.5 in the terminal and in the desktop app (tip once, measuring from real usage numbers); Claude Code on
  Linux (skill loaded by itself, transcript measured, tip given); Claude Code on Windows (`python3` missing,
  see CHANGELOG); Claude Desktop (ZIP upload accepted, script ran, no transcript measurement possible). In
  these runs the agent partly named saving amounts and thresholds that the tool does not state; version 0.2.2
  changes the skill text for that.
- Unit tests of 0.2.2 (including the ZIP build).

Not tested yet: versions 0.2.2 and 0.2.3 with a real model (their text changes are untested in their effect on
the agent's behaviour), the plugin on Windows and macOS, Codex.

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
content from your chat, including personal data. Location: `~/.tidy-context/` (script) or
`<HERMES_HOME>/plugin-data/` (Hermes plugin, exact files in "What it reads, writes and sends"). You are responsible for it: do not put it into public repositories,
cloud folders or tickets; to delete, remove the folder.

**Trademarks:** Hermes Agent is a product of Nous Research, Inc.; Claude and Claude Code are products of
Anthropic; Codex and OpenAI are designations of OpenAI. The names belong to their owners and only describe the
environment of use. This package is an independent project of consilom and is not developed, reviewed,
endorsed or supported by the companies named.
