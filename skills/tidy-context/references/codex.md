# Codex (experimental)

Status: **experimental and untested.** Only the skill part is described here; no Codex run has been made
for this repository yet (planned). Treat everything below as documentation reading, not as an
observed result.

## What the documentation says (developers.openai.com/codex/hooks, read 02.12.2026)

- Hooks live in `hooks.json` or inline `[hooks]` in `config.toml`, in `~/.codex/` or `<repo>/.codex/`;
  installed plugins can bundle `hooks/hooks.json`.
- Events relevant here: `UserPromptSubmit`, `SessionStart` (matchers such as `startup|resume` or
  `^compact$`), `PreCompact`, `PostCompact`, `PostModelRequest`.
- Command hooks can return `additionalContext` (default limit 2,500 tokens, then Codex stores the full text
  and sends a preview) via `hookSpecificOutput`.
- Non-managed hooks must be reviewed and trusted (`/hooks`) before they run; a changed hook needs a new review.
- Hook input has `transcript_path`, but the documentation says the transcript format is **not a stable
  interface** and may change.

## Consequence

Measuring from the Codex transcript is not built into the core (only the Claude Code transcript and plain
usage numbers are). With Codex use `measure --tokens <n>` with the number Codex shows, or the message
count. Codex has its own `/compact` (developers.openai.com/codex/cli/slash-commands, read 02.12.2026);
pass `--compact-command /compact` to `offer` so the tip names it. The handover safeguard (file,
check, continuation text) is tool-independent and
works the same way.

Skill location: `~/.agents/skills/tidy-context/` or the path your Codex version documents (not checked).
