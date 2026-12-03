---
name: tidy-context
description: Use when a chat gets long or token-heavy, or the user asks to save tokens. Applies 4 measured token-saving habits and 1 cost rule; measures the fill level and tips to compact.
version: 0.2.3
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

**Never name an amount of saving.** Do not give a percentage or a token number as the expected saving, not as
an example and not as a range. The test values come from a small test (one model, one or two runs per
habit, mostly a test harness) and show that a mechanism works, not what this chat will save; they are only
in `references/measures.md`. If the user asks how much a habit saves, say that it cannot be forecast and
offer to measure the chat with `measure` before and after; that number is one measurement, not a promise.

Built for Hermes (plugin and skill) and for agents that can load a skill and run one Python command.
Tested so far (all with version 0.2.1): Hermes 0.23.5 (terminal chat and desktop app), Claude Code on Linux
(headless run with a small model), Claude Code on Windows (led to the Python rule below), Claude Desktop (skill
upload and one script run; no transcript there). Versions 0.2.2 and 0.2.3 were not tested again with a model. Codex is
untested. Needs Python 3.9 or newer and nothing else. The package never sends anything anywhere and needs no
account; your tool still sends your chat to your model provider as before.

## When to use

- The user asks to save tokens, says the chat is long, slow or expensive.
- You are about to give a sub-agent a task, or to write or extend a standing instruction file.
- A long task goes on and the chat is getting full.

## The 4 saving habits (measured values and limits: `references/measures.md`, for you, not to quote as a promise)

1. **Keep standing texts lean.** System prompt, AGENTS.md, CLAUDE.md and other rule files are sent with
   every call. Remove doubled rules, move rarely needed knowledge into skills or files that are read on
   demand. Check the installed skills too: every installed skill costs tokens in every chat, so skills that
   are not used are worth removing (the user decides which). The test of this habit only counted the deletion
   of doubled lines in a made-up file; it says nothing about real files.
2. **Give sub-agents a short package, not the history.** Pass the changed part plus the criteria, not the
   whole chat. The test was a constructed contrast; in the behaviour test the model already packed short
   without the skill and the sub-agent with the skill used more tokens, so no saving from the skill itself
   was shown.
3. **Compact on purpose while one task goes on.** When the chat is long and the same task continues,
   suggest the tool's own compaction with a focus: Hermes `/compress <focus>`, Claude Code `/compact
   <what to keep>`, Codex `/compact`. The user types it; you cannot. The test used a simulated compaction in
   a test harness, not the tool's own command.
4. **Use the tool's own saving switches, with care.** Hermes: `/tidy-context switches` (plugin) or
   `references/hermes.md` lists them. The test used deliberately low values; output and run time grew, and
   values written as `NAME_n = value` were lost in compaction. Fewer tokens is not always lower cost. The test
   values are not a recommendation for real work.

## Cost rule: do not switch the model in the middle of a chat

A switch makes the prompt cache start over, and the next turns pay for writing it again. Measured in one run
only (no saving claimed): the turns after the switch cost about twice as much price-weighted. This is one run,
not a promise; say so when you cite it (values in `references/measures.md`). Switch models at the start of a
new chat instead.

## Run the script

The commands below say `python3`. The name of Python differs: macOS and Linux use `python3`; Windows usually
uses `python` (`python3` there is often only a Microsoft Store placeholder that fails, for example with exit
code 49 or "Python was not found"). If the first call fails because the command is not found, try the other
name before you say anything about Python; say that Python is not available only when both names fail.
Run the commands from this skill's folder (the folder that holds this SKILL.md).

## Measure and tip (command line, one JSON line per call)

```
python3 scripts/tidy_context.py status
python3 scripts/tidy_context.py measure --transcript <transcript file>
python3 scripts/tidy_context.py offer --transcript <transcript file> --compact-command "/compact <what to keep>"
python3 scripts/tidy_context.py measure --tokens <number the tool shows> --context-length <window of the model>
```

How to measure:

- Claude Code: always `--transcript <file>` (it lies under `~/.claude/projects/<project>/<session-id>.jsonl`,
  see `references/claude-code.md`). Use `--tokens` only when no transcript file exists.
- Hermes: the plugin measures by itself.
- Claude Desktop (cloud environment) and other tools without a transcript file: pass the number the tool
  shows (`/context`, `/usage`, `/status`) with `--tokens`. Never type a number you made up or took from an
  example. If no number is available, say so; about 90 messages is the rough fallback.

`offer` decides whether the one-time tip is due. Exit 0: the tip is due and the text is in `text`. Exit 1 with
`action: none` (for example `below_threshold` or `already_offered_this_cycle`): nothing is due; say so in one
sentence and do not work around it (no new session, no other command).

When the tip is due: answer the user first, then give the tip once, in plain words, at most three sentences, in
your own wording (habit 3). Do not paste the instruction text of `offer` to the user and do not read it out.

Tip threshold: 120,000 prompt tokens or 90 messages, whichever comes first. That is the built-in default
(`threshold_source: fallback`); in the Hermes plugin it is 60 % of Hermes' own compaction point, and it can be
changed in `references/settings.md`. Only the value that `offer` prints in `threshold_tokens` counts. Do not
name any other threshold (no "150k", no "75 %") and do not work one out yourself.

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

`python3 scripts/tidy_context.py status` prints the build label (`tidy-context 0.2.3`), the effective
settings and the state folder. After a tip, the event log `~/.tidy-context/events.log` has an `offer` line
with the same build label.

## Other tools

- Hermes: `references/hermes.md`
- Claude Code (also Windows): `references/claude-code.md`
- Claude Desktop: `references/claude-desktop.md`
- Codex (experimental): `references/codex.md`
- Measured values and dropped habits: `references/measures.md`
- Handover file format (safeguard): `references/handover-file.md`
- Settings: `references/settings.md`

## Publisher

consilom GmbH, Tutzing (imprint: https://www.consilom.com/impressum/). MIT license, no warranty. Hermes, Claude,
Claude Code, Codex and OpenAI are names of their owners and only describe the environment of use; this is
an independent project. Repository: https://github.com/consilom-ai/tidy-context. Details: README of the repository.
