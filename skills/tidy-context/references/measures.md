# Measured values: 4 saving habits, 1 cost rule, 1 safeguard

Purpose of this package: use fewer tokens. A habit is in the package only if a short A/B test showed a
token saving. Nothing in this file is a promise of savings.

The values below are test values for readers who want to know where the habits come from. They are not an
expectation for any other chat and an agent must not quote them to a user as a saving (see SKILL.md). If a
user wants a number for their own chat, measure it with `measure` before and after.

## Where the numbers come from

- **Short test**: A/B tests by consilom on 02.12.2026, model claude-haiku-5-5, thinking off, tool
  version 0.1.1. One or two runs per habit, small sample. All tests except habit 4 ran in a small test
  harness (an own mini agent with the Anthropic API; the skill text was loaded into the system prompt), not
  in a full Hermes, Claude Code or Codex session. Habit 4 ran in a real Hermes built from source (commit
  a428f5344f) with its own home folder. "Tokens" = input + cache read + cache write; output is shown apart.
  "Price-weighted" = input 1, cache write 1.25, cache read 0.1, output 5 (an assumption from the ratio of
  Anthropic list prices, no price stated). Raw values: `docs/messungen.md` in the repository.

## Checks in real tools (version 0.2.1, 03.12.2026, consilom)

Not saving measurements; they only show how the skill and the plugin behaved. One run each, so no statement
about every setup.

- Claude Code on Linux (headless, small model): skill loaded by itself, transcript measured, tip given, cost
  rule explained. Findings: the agent printed the instruction text instead of three sentences, used `--tokens`
  instead of `--transcript` once, and worked around a "nothing due" answer by starting a new session.
- Claude Code on Windows (PowerShell): `python3` failed (Store placeholder, exit code 49); the agent did not
  switch to `python` by itself. In five of five answers it named saving amounts taken from this skill's older
  main text, and it named thresholds (150k, 160k, 75 %) that the tool does not use. Version 0.2.2 changes the
  text for these points; the effect on the agent was not measured.
- Claude Desktop (cloud environment): upload accepted, script ran, no transcript measurement possible, no
  saving promise.
- Hermes 0.23.5, terminal chat: tip once, none on the next message, measurement from real usage numbers.
- Hermes 0.23.5, desktop app, test threshold 5,000 prompt tokens: after `/compress` a second tip came
  (`offers: 2`, `token_source: compaction`, 9,176 tokens). That is by design: a compaction starts a new tip
  cycle, at most `max_offers_per_chain` (default 2) tips per chain. It only happens when the chat is still
  above the threshold after the compaction, as with this very low test value. The plugin's number after a
  compaction (9,169 in that run) was about 19,700 lower than the figure Hermes showed (28,887). Most likely cause:
  Hermes hands the plugin a rough estimate of the messages only (read in the Hermes source,
  `gateway/session_mutation_compress.py`, 03.12.2026), while its own display adds system prompt and tool
  definitions (the source says tool definitions alone can add 20-30K). That is the probable cause, not a
  measured one; the parts were not measured separately. With the next real usage number the plugin uses the full prompt size again.

## The 4 saving habits

| # | Habit | Status | Values and limits |
| --- | --- | --- | --- |
| 1 | Keep standing texts lean (system prompt, rule files) | passed (mechanics) | One run: sample rule file with doubled rules 7,552 tokens, cleaned 878 tokens (counted with the token counting API), control answer right in both. Arithmetic example: (7,552 - 878) / 7,552 = 88.4 %. The doubling was put in on purpose, so this measures deleting, not a habit, and holds for that file only; for real files the effect is smaller and no figure is given |
| 2 | Sub-agents get a short package, not the history | passed (mechanics) | One run: same review by a sub-agent with the whole history (121,126 characters) 136,469 tokens, with a package (296 characters) 2,064 tokens, 3 of 3 findings in both. This is a constructed contrast (the whole history against a 296-character package). Behaviour test (counter-finding): the model packed short already without the skill (packages of 405 and 402 characters), the skill showed no change in behaviour, and the sub-agent with the skill used more tokens, 12,744 against 2,760 without |
| 3 | Compact on purpose while one task goes on (Hermes `/compress <focus>`, Claude Code `/compact <what to keep>`, Codex `/compact`) | passed | Two runs: 20-turn script, compaction after turn 12; turns 13 to 20 incl. the compaction call 174,003 against 227,841 tokens (minus 24 %) and 147,779 against 221,799 (minus 33 %); 5 of 5 checks in both runs. Limit: the compaction was simulated (the model writes a summary that replaces the history), not the tool's own compressor; only eight follow-up turns |
| 4 | Use the tool's own saving switches, with care | passed with reservation | Real Hermes, 12 turns with ten large file reads (about 24,000 characters each), variant B twice, A once. B: `compression.threshold_tokens: 30000`, `proactive_prune_tokens: 18000`; A: defaults. Neutral values: 581,872 against 2,028,192 tokens incl. compaction calls (minus 71 %), 12 of 12 checks right. Reservation: output 7,549 against 3,359 (about 2.2 times), run time 234 s against 58 s (about 4 times), price-weighted only minus 4 %. A second run with values written as `SCHLUESSEL_n = value` ("key" in German) lost them: Hermes masks such lines as possible secrets when it compacts (minus 63 % tokens, 0 of 6 recall checks, price-weighted plus 36 %). 30,000 is a hard test value, not a recommendation. Not tested: `idle_compact_after_seconds`, `tail_mode`, background review, any other value |

## Cost rule (kept, no saving claimed)

| Rule | Status | Values and limits |
| --- | --- | --- |
| Do not switch the model in the middle of a chat | rule shown | One run, 8 turns, switch after turn 4 (claude-haiku-5-5 to claude-haiku-4-5): cache write in turns 5 to 8 was 6,940 against 407 without the switch; price-weighted 11,680 against 5,572 (plus 110 %). In plain token count the switch run is smaller (the cache reads are missing); what costs is the new cache write. Two model versions only |

## Safeguard, not a saving (not part of the saving promise)

| Tool | Status | Why it is kept, and its limit |
| --- | --- | --- |
| Handover file with fixed headings and credential scan (`check`, `finish`, `latest`) | passed as a quality check, no token effect | 12 of 12 test files (6 good, 6 bad: fake keys, a URL with a password, a missing heading) classified right. Kept as a safeguard: compaction loses details, the file keeps them when the user restarts in a fresh chat on purpose. No token number is claimed. It does not save tokens: see "Hand over early" below. The scan knows only its built-in patterns |

## Tested, not passed (not in the package)

| Former habit | Criterion | Short-test values |
| --- | --- | --- |
| Hand over early to a fresh chat instead of running on | at least 30 % fewer tokens over turns 13 to 20 | turns 13 to 20 minus 18 % and minus 15 %; incl. writing and reading the handover plus 5 % and plus 27 %. The new chat re-read many files. In the same test compaction (habit 3) was better |
| Read targeted (line ranges, search, big output to a file) | at least 50 % fewer tool-output characters, 30 % fewer tokens, 3 of 3 right | tokens plus 81 % and plus 63 % (the skill text costs in every call), tool characters minus 6 % and minus 40 %; right 3/3 and 2/3 (without skill 2/3 and 3/3). The model already read targeted without the skill |
| Collect no screenshots; look once at the end | at most 1 image, at least 20 % fewer tokens | tokens plus 88 % and plus 118 %; images 0 and 3 (without skill 0 and 2) |
| Progress file after each work step | 9 of 10 facts after compaction, clearly fewer without | 10 of 10 with and without the habit; no progress file was written; tokens plus 32 % |
| Recurring work as a script | runs 2 and 3 at least 50 % fewer tokens | plus 6 %; no script was written; results the same |

Not passing here means: not shown in this small test with this model. It does not prove that a habit never
helps.

The test harness is not part of the repository; the values are single measurements and cannot be re-run from it.
