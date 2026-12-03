# Hermes

Two ways to use tidy-context in Hermes. They can be combined.

## 1. Plugin (automatic)

The folder `hermes/tidy-context/` of the repository is a standalone Hermes plugin (version in
`plugin.yaml`, needs Hermes 0.22.3 or newer: the hook `post_compaction` does not exist before). Install by copying the folder to
`<HERMES_HOME>/plugins/tidy-context/` and enabling it in two steps:

```
hermes plugins enable tidy-context
hermes tools enable tidy-context --platform cli      # repeat for every platform you use
```

The second step is needed: a plugin tool reaches the model only once its toolset is enabled for the
platform (found in the isolated test of 02.12.2026). Hermes then lists the tool behind its tool search
(`tool_search` / `tool_call`) instead of in the direct tool list; the offer text tells the model that.

What it does, on every human surface (terminal, desktop, messaging; never cron, kanban or sub-agents):

- `post_api_request`: remembers the real prompt size of the last call (input + cache read + cache write).
- `pre_llm_call`: when the size passes the threshold, adds the tip text to that one turn. The agent
  answers the user first, then gives one tip: compact now with `/compress <focus>` if the same task goes
  on (habit 3 in `measures.md`); only on a topic change it may add the optional handover question.
- `post_compaction`: starts a new tip cycle after Hermes compacted (the tip count per chain stays).
- Tool `tidy_context_finish` (handover safeguard, not a saving): checks the handover file and returns the
  continuation text. It sends nothing.
- Slash command `/tidy-context`: status. `/tidy-context switches` lists Hermes' own saving switches that are off
  (read-only, habit 4). `/tidy-context latest` prints the path of the newest handover file.

The threshold is 60 % of the point where Hermes compacts by itself, derived read-only from `config.yaml`
(`compression.threshold`, `compression.threshold_tokens`, small windows raised to 0.75 like Hermes does).
If that cannot be read, 120,000 prompt tokens apply. Message count 90 is a second trigger.

### Behaviour after a compaction (observed 03.12.2026, Hermes desktop app, version 0.2.1)

- A compaction starts a new tip cycle. If the chat is still above the threshold afterwards, the next turn
  gets a second tip (counted: `offers: 2` in the event log). At most `max_offers_per_chain` tips (default 2)
  are given per chain; a third is suppressed (`max_offers`). This is intended. It shows up mainly with very
  low test thresholds (the test used 5,000); with the default derived from Hermes' compaction point a
  compacted chat is normally far below it.
- Right after a compaction the plugin works with the number Hermes hands over in the `post_compaction` hook
  (`token_source: compaction` in the log). According to the Hermes source that number is a rough estimate of
  the messages only. The size Hermes shows in its own status line probably also counts system prompt and tool
  definitions, which would explain why it is higher (in the test by about 19,700 tokens: 9,169 against 28,887;
  the cause was read in the source, not measured). From the next real usage number on, the plugin uses the
  full prompt size. Treat the post-compaction number as a lower bound, not as the size of the next call.

### Settings (config.yaml)

```yaml
plugins:
  entries:
    tidy-context:
      settings:
        mode: offer          # off | log | offer
        language: en         # en | de
        # threshold_tokens: 100000
```

All keys: `settings.md`. Start with `mode: log` if you want to watch first: the plugin then only writes
`would_offer` lines to `<HERMES_HOME>/plugin-data/tidy-context/events.log`.

### Where things are

- Handover files: `<HERMES_HOME>/plugin-data/tidy-context/handovers/`
- Log: `<HERMES_HOME>/plugin-data/tidy-context/events.log` (JSON lines, every line carries the build label)
- Per-session state: Hermes' plugin state store (survives restarts)

## 2. Skill only

Copy this skill folder to `~/.hermes/skills/tidy-context/` (or `hermes skills install` from a source that
holds it). No automatic trigger; the agent runs `scripts/tidy_context.py` when the user asks or when it
notices a long chat. Pass the numbers Hermes shows (`/context`, `/usage`) with `--tokens`.

## Hermes' own switches (what `/tidy-context switches` reports)

From the Hermes documentation, section Context Compression (checked 02.12.2026 against the docs of
Hermes 0.23.5):

| Key under `compression:` | Default | Effect |
| --- | --- | --- |
| `threshold_tokens` | null (off) | Absolute cap: compaction starts at the lower of ratio and this number |
| `proactive_prune_tokens` | 0 (off) | No-model prune of old, large tool results once the history passes this size; breaks the prompt cache once per prune |
| `idle_compact_after_seconds` | 0 (off) | Compacts a chat you return to after this idle time, before the first reply |
| `tail_mode` | `lean` | `lean` keeps a smaller verbatim tail after compaction, `legacy` keeps more. `lean` is already the default |

Whether a given value saves tokens in your setup is **untested**. One short test with deliberately low
values (`threshold_tokens: 30000`, `proactive_prune_tokens: 18000`) used about 71 % fewer tokens, but about
2.2 times the output and 4 times the run time, price-weighted only about 4 % less (see `measures.md`,
habit 4). Hermes masks lines like `NAME = value` as possible secrets when it compacts; such values can be
lost after compaction.
