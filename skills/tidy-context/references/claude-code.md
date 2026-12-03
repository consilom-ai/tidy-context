# Claude Code

Status: the skill works today. The automatic part (hooks that run the check by themselves) belongs to the
Claude Code plugin of this repository, which is **not built or tested yet** (planned). Everything
below that says "hook" is the intended design from the documentation, not an observed result.

## Skill (works now)

Put this folder in `~/.claude/skills/tidy-context/` (all projects) or `.claude/skills/tidy-context/`
(one project). Claude Code loads it when the description matches, or on request.

Measure the current chat from its transcript. Claude Code writes the transcript as JSON lines under
`~/.claude/projects/<project>/<session-id>.jsonl`; the last assistant entry carries `message.usage`.

```
python3 scripts/tidy_context.py measure --transcript ~/.claude/projects/<project>/<session-id>.jsonl
```

Prompt size = `input_tokens` + `cache_read_input_tokens` + `cache_creation_input_tokens` of the last
main-chain assistant entry (sub-agent entries with `isSidechain` are skipped). Observed on this server on
02.12.2026 with Claude Code 2.1.291: such a line parses and gives the number.

The transcript format is not a stable interface (the Codex documentation says so for its own; assume the
same here). If the command finds no usage block it says so (`ok: false`), it does not guess.

Window size: pass `--context-length` if you know it (for the fill percentage); the default offer
threshold in Claude Code is the fixed 120,000 prompt tokens, because the compaction point of Claude Code
is not read.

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
