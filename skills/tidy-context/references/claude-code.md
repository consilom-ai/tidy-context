# Claude Code

Status: the skill works. Checked so far (version 0.2.1, 03.12.2026): on Linux (headless run, small model) the
skill loaded by itself, measured the transcript and gave the tip; on Windows (PowerShell) it loaded, but the
agent did not switch from `python3` to `python` by itself (see "Windows" below; addressed in 0.2.2 by a text
change, not tested again with a model). The automatic part (hooks that run the check by themselves) belongs to the Claude Code plugin of
this repository, which is **not built or tested yet** (planned). Everything below that says "hook" is the
intended design from the documentation, not an observed result.

## Skill (works now)

Put this folder in `~/.claude/skills/tidy-context/` (all projects) or `.claude/skills/tidy-context/`
(one project). Claude Code loads it when the description matches, or on request.

Which Python: the commands say `python3`. On Windows the name is usually `python`; `python3` there is often
only a Microsoft Store placeholder that fails (exit code 49, "Python was not found"). If the first call
fails because the command is not found, try the other name. Say that Python is missing only if both fail.

Measure the current chat from its transcript. Claude Code writes the transcript as JSON lines under
`~/.claude/projects/<project>/<session-id>.jsonl`; the last assistant entry carries `message.usage`. Always use
`--transcript` in Claude Code; `--tokens` only if no transcript file exists (a number copied from `/context`
is not an independent measurement).

```
python3 scripts/tidy_context.py measure --transcript ~/.claude/projects/<project>/<session-id>.jsonl
python3 scripts/tidy_context.py offer --transcript ~/.claude/projects/<project>/<session-id>.jsonl --compact-command "/compact <what to keep>"
```

Prompt size = `input_tokens` + `cache_read_input_tokens` + `cache_creation_input_tokens` of the last
main-chain assistant entry (sub-agent entries with `isSidechain` are skipped). Observed on this server on
02.12.2026 with Claude Code 2.1.291: such a line parses and gives the number.

The transcript format is not a stable interface (the Codex documentation says so for its own; assume the
same here). If the command finds no usage block it says so (`ok: false`), it does not guess.

Window size: pass `--context-length` if you know it (for the fill percentage); the default offer
threshold in Claude Code is the fixed 120,000 prompt tokens (or 90 messages), because the compaction point
of Claude Code is not read. Only the value `offer` prints in `threshold_tokens` counts; an agent must not
name another threshold.

## Windows (PowerShell)

Checked on 03.12.2026 by consilom (version 0.2.1): `python3` failed there (Store placeholder, exit
code 49), `python` is the working name. From 0.2.2 the skill text tells the agent to try the other name; the
text of the tip (the `finish` command line it names) uses the Python that is actually running.

```
# unpack the release ZIP (it holds one folder, tidy-context) into the skills folder of all projects
$skills = "$env:USERPROFILE\.claude\skills"
New-Item -ItemType Directory -Force $skills | Out-Null
Expand-Archive -Path .\tidy-context-skill-0.2.3.zip -DestinationPath $skills
python "$skills\tidy-context\scripts\tidy_context.py" status
```

The transcript folder is `.claude\projects\<project>\` under the user profile as well; this was **not
checked on Windows** (on Linux it is `~/.claude/projects/`). Paths with spaces need quotes. The
PowerShell lines above were written from the documentation and were not run on Windows by the authors.

## Hooks (design, not yet built)

- `UserPromptSubmit`: runs a command, reads `transcript_path` and `session_id` from the hook input on
  stdin, calls `offer`, and returns the offer text as `additionalContext` (the docs: plain stdout and
  `additionalContext` are added as context; `UserPromptSubmit` cannot replace the prompt, only add context;
  output is capped at 10,000 characters).
- `SessionStart` (matcher `compact`/`resume`): re-arms the offer after a compaction.
- Hook text must read as project information, not as an out-of-band system command, or Claude may show it
  to the user instead of acting on it (stated in the hooks reference).

Source: Claude Code hooks reference (code.claude.com/docs/en/hooks), read 02.12.2026.

## Built-in saving habits

- `/compact <what to keep>`: compaction with a hint of what to keep (habit 3 in `measures.md`; the test
  used a simulated compaction, Claude Code's own `/compact` was not measured).
- Pass `--compact-command "/compact <what to keep>"` to `offer` so the tip names the right command.
- `/clear` plus a handover file: safeguard for a deliberate restart, not a token saving (early handover did
  not pass the test).
- Switches in settings: not checked against the documentation yet.
