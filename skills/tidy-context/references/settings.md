# Settings

Optional. Without any file the defaults apply. Standalone and Claude Code/Codex: JSON file
`~/.tidy-context/config.json` (or `--config <file>`, or `$TIDY_CONTEXT_CONFIG`). Hermes: see
`references/hermes.md` (settings live in config.yaml under the plugin entry).

| Key | Default | Meaning |
| --- | --- | --- |
| `mode` | `offer` | `off` (nothing), `log` (only write would_offer lines to the log), `offer` (give the one-time tip in the chat) |
| `language` | `en` | `en` or `de`: language of the tip text and the required headings |
| `threshold_tokens` | unset | Give the tip at this prompt size. Overrides everything below |
| `threshold_fraction` | `0.6` | Share of the tool's own compaction point (when it is known) |
| `fallback_threshold_tokens` | `120000` | Used when neither of the above is known (for example Claude Code) |
| `threshold_messages` | `90` | Second trigger: message count. `0` switches it off |
| `max_offers_per_chain` | `2` | Tips per conversation chain (a chain survives compactions) |
| `surfaces` / `disabled_surfaces` | empty | Allow-list / block-list of surfaces (`cli`, `desktop`, `slack`, ...). Background runs are never offered |
| `handover_dir` | `<home>/handovers` | Where handover files live |
| `required_sections` | by language | The headings the file must have |
| `question` | by language | The optional handover question, asked only on a topic change (placeholder `{tokens_approx}`) |
| `instruction` / `instruction_file` | built in | Replace the whole tip text (placeholders: `{tokens}`, `{tokens_approx}`, `{limit_note}`, `{question}`, `{messages}`, `{sections_list}`, `{sections_count}`, `{suggested_path}`, `{handover_dir}`, `{date}`, `{finish_step}`, `{compact_command}`) |
| `estimate_overhead_tokens` | `40000` | Allowance for system prompt and tool schemas when only a character estimate exists |
| `max_file_bytes` / `min_file_chars` | `500000` / `200` | File size limits |
| `secret_patterns` | empty | Extra regular expressions for the credential scan |
| `log_file` | `<home>/events.log` | JSON-lines event log (rotates at 1 MB) |
| `log_measurements` | `false` | Also log every measurement (Hermes) |

Why 40,000 for the overhead: in one measured Hermes session the character estimate was 122,943 against a
real prompt of about 166,500 tokens, and fresh sessions start at 42,000 to 45,000. The estimate is only a
fallback until the first real usage number arrives.

Broken values never raise: every key falls back to its default.
