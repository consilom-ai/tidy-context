---
name: tidy-context
description: Use when a chat gets long or token-heavy, or the user asks to save tokens. Applies 4 measured token-saving habits and 1 cost rule; measures the fill level and tips to compact.
version: 0.2.1
license: MIT
metadata:
  author: consilom GmbH
  hermes:
    tags: [tokens, context, cost, compaction]
---

# tidy-context

Purpose: use fewer tokens. Every turn of a chat sends the whole history again, and fixed texts (system
prompt, rule files) are sent with every call. This skill holds only the habits that showed a token saving
in a short A/B test, plus one cost rule. Everything else that was tested and did not pass is left out
(listed in `references/measures.md`).

The numbers below come from a small test: one model (claude-haiku-5-5), one or two runs per habit, mostly
a test harness and not a full agent session. They show that the mechanism works, not how much you will
save. Never promise an amount to the user.

Built for Hermes (plugin and skill) and for agents that can load a skill and run one Python command.
Tested: Hermes 0.23.5 (plugin run in version 0.1.0; later versions by unit tests). For Claude Code only
reading the transcript was checked, Codex is untested. Needs Python 3.9 or newer and nothing else. The
package never sends anything anywhere and needs no account; your tool still sends your chat to your model
provider as before.

## When to use

- The user asks to save tokens, says the chat is long, slow or expensive.
- You are about to give a sub-agent a task, or to write or extend a standing instruction file.
- A long task goes on and the chat is getting full.

## The 4 saving habits (details, raw values, limits: `references/measures.md`)

1. **Keep standing texts lean.** System prompt, AGENTS.md, CLAUDE.md and other rule files are sent with
   every call. Remove doubled rules, move rarely needed knowledge into skills or files that are read on
   demand. Test (mechanics only, one run): a sample rule file with built-in doublings 7,552 tokens, cleaned
   878 tokens, same control answer. This is an arithmetic example (the doubling was put in on purpose): it
   measures deleting, not a habit, and says nothing about real files.
2. **Give sub-agents a short package, not the history.** Pass the changed part plus the criteria, not the
   whole chat. Test (mechanics only, one run): the same review cost the sub-agent 136,469 tokens with the
   whole history and 2,064 with a 296-character package, 3 of 3 findings in both. A constructed contrast. In the
   behaviour test the model already packed short without the skill, and the sub-agent with the skill used
   more tokens (12,744 against 2,760), so no saving from the skill was shown.
3. **Compact on purpose while one task goes on.** When the chat is long and the same task continues,
   suggest the tool's own compaction with a focus: Hermes `/compress <focus>`, Claude Code `/compact
   <what to keep>`, Codex `/compact`. The user types it; you cannot. Test (test harness, two runs, the
   compaction was simulated, not the tool's own): the next eight turns including the compaction call used
   24 % and 33 % fewer tokens, task checks 5 of 5 in both.
4. **Use the tool's own saving switches, with care.** Hermes: `/tidy-context switches` (plugin) or
   `references/hermes.md` lists them. Test in a real Hermes (two runs of the variant, deliberately low test
   values `threshold_tokens: 30000`, `proactive_prune_tokens: 18000`, ten very large file reads): 71 % fewer
   tokens incl. the compaction calls, all checks right. Reservation: output about 2.2 times, run time about 4
   times, price-weighted only about 4 % less. A second run with values written as `NAME_n = value` lost all 6 of them (Hermes masks such lines),
   63 % fewer tokens but price-weighted 36 % more. The test values are not a recommendation for real work.

## Cost rule: do not switch the model in the middle of a chat

A switch makes the prompt cache start over. Test (one run, no saving claimed): after the switch the
cache was written anew (6,940 against 407 tokens over four turns); price-weighted those turns cost about
twice as much. Switch models at the start of a new chat instead.

## Measure and tip (command line, one JSON line per call)

Run from this skill's folder (the folder that holds this SKILL.md):

```
python3 scripts/tidy_context.py status
python3 scripts/tidy_context.py measure --transcript <file>     # Claude Code transcript
python3 scripts/tidy_context.py measure --tokens 123456 --context-length 200000
python3 scripts/tidy_context.py offer --tokens 150000 --session <id> --compact-command "/compact <what to keep>"
```

`offer` decides whether the one-time tip is due (exit 0 prints it in `text`; exit 1 means: do not bring it
up). Follow the text: answer the user first, then give the tip once (habit 3). Measuring: Claude Code
`measure --transcript <path>`; Hermes does it in the plugin; otherwise pass the number the tool shows
(`/context`, `/usage`, `/status`) with `--tokens`. If no number is available, say so; about 90 messages
is the rough fallback.

Exit codes: 0 = ok, 1 = negative result with the reason in the JSON, 2 = usage error (for example a
`--transcript` file that does not exist: `Transcript file not found: <path>`). State lives in
`~/.tidy-context/` (or `$TIDY_CONTEXT_HOME`). Settings are optional: `references/settings.md`.

## Safeguard, not a saving: handover file

Not part of the saving promise. In the test, an early handover to a fresh chat saved nothing once its own
cost was counted (the new chat re-read many files); compaction did better. The handover file is kept
as a safeguard: compaction (habit 3) loses details, and the file keeps them when the user restarts in a
fresh chat on purpose, for example on a topic change. No token number is claimed for it. Its checker
classified 12 of 12 test files right (required headings, credential scan).

Only when the user wants it:

```
python3 scripts/tidy_context.py check <handover-file>
python3 scripts/tidy_context.py finish <handover-file> --topic "<topic>" --summary "<2-3 sentences>" --session <id>
python3 scripts/tidy_context.py latest
```

Write the file with five headings (Starting point, Decisions, Open points, Next steps, Pitfalls). Write
only what the next chat needs. No credentials, no personal data of third parties, no customer data unless the
user asks. Run `check`, then `finish`; give the user the path and the `continuation_message`. After `check`, tell the user: the scan finds only
known patterns; read the file before you move or share it. Never say the file is safe. Do not start a new
chat yourself and do not delete the old one. Format: `references/handover-file.md`. When a message starts
with "Continue the conversation" or names a handover file: read that file first, state where things stand
in two or three sentences, then start with the first next step.

## Pitfalls

- A skill never triggers itself. Without the Hermes plugin (or hooks) the check runs only when you or the
  user start it. Say so if asked "will it warn me?".
- Hermes masks lines like `NAME = value` as possible secrets when it compacts; such values can be lost
  after `/compress` or automatic compaction. Keep important values in a file, not only in the chat.
- Fewer tokens is not always lower cost: with low switch values the output and run time grew (habit 4).
- The measured size is the prompt of the last call. A new message adds to it.
- Never claim a saving you did not measure. Report numbers from `measure`, not from feel.
- Do not install or run anything beyond the commands above. The core uses the Python standard library only.

## Verification

`python3 scripts/tidy_context.py status` prints the build label (`tidy-context 0.2.1`), the effective
settings and the state folder. After a tip, the event log `~/.tidy-context/events.log` has an `offer` line
with the same build label.

## Other tools

- Hermes: `references/hermes.md`
- Claude Code: `references/claude-code.md`
- Codex (experimental): `references/codex.md`
- Measured values and dropped habits: `references/measures.md`
- Handover file format (safeguard): `references/handover-file.md`
- Settings: `references/settings.md`

## Publisher

consilom GmbH, Tutzing (imprint: https://www.consilom.com/impressum/). MIT license, no warranty. Hermes, Claude,
Claude Code, Codex and OpenAI are names of their owners and only describe the environment of use; this is
an independent project. Repository: https://github.com/consilom-ai/tidy-context. Details: README of the repository.
