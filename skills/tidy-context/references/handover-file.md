# Handover file (safeguard, not a saving)

Not part of the token-saving promise: in the short test an early handover saved nothing once its own cost
was counted (see `measures.md`). It is kept as a safeguard: compaction loses details, the file keeps them
when you restart in a fresh chat on purpose.

A handover file is plain markdown that lets a fresh chat continue the work without the old history.
Written by the agent after the user said yes; checked by `check` / `finish` before it is accepted.

## Rules (checked by the tool)

- Location: inside the handover folder (default `~/.tidy-context/handovers/`, in Hermes
  `<HERMES_HOME>/plugin-data/tidy-context/handovers/`). A path outside it is refused, symlinks included.
- Name: `<YYYY-MM-DD>_<topic-slug>.md`. Extension `.md` is required.
- Size: at least 200 characters, at most 500,000 bytes (settings `min_file_chars`, `max_file_bytes`).
- Five headings, one markdown heading line each (`#` to `######`), case does not matter and `ae/oe/ue` is
  accepted for umlauts:
  English: Starting point, Decisions, Open points, Next steps, Pitfalls.
  German: Ausgangslage, Entscheidungen, Offene Punkte, Nächste Schritte, Stolpersteine.
- No credentials. The scan looks for private key blocks, AWS, Slack, GitHub, Anthropic, OpenAI and Google
  keys, bearer tokens, URLs with a password and lines like `password = ...` or `token: ...`. It reports the
  pattern name and line number, never the value. A false alarm: rephrase the line (describe, do not paste).

## Content guide

| Heading | What goes in |
| --- | --- |
| Starting point | 2 to 4 sentences: goal, who it is for, current state. One line `Measured: about N tokens on <date>`. |
| Decisions | What was decided and why. Rejected options with the reason, so nobody tries them again. |
| Open points | What is unclear or waiting for someone. |
| Next steps | Numbered, doable by someone who was not there: who does what, with which file path or command, in which order. |
| Pitfalls | Things that went wrong or look right but are not. |

Facts, not story. Paths and commands exact. Names of credentials only, never their values.

Write only what the next chat needs. No credentials, no personal data of third parties, no customer data
unless the user asks. After `check`, tell the user: the scan finds only known patterns; read the file before
you move or share it. Never say the file is safe. The scan does not find personal data or business secrets.

## Continuation text

`finish` returns `continuation_message`: one short paragraph that starts with "Continue the conversation
'<topic>'", names the file and holds the summary. The user pastes it into a new chat. The new chat reads
the file first, states the position in two or three sentences, then starts with the first next step.
