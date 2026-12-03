# Claude Desktop

Status (version 0.2.1, 03.12.2026, checked by consilom on the German desktop app): the ZIP upload
was accepted, the script ran (`offer`, exit code 0), and the agent adapted the tip itself (`/compact` does not
exist there). The agent gave no saving promise in that run. One run, one account; not a guarantee for every
setup. The exact wording of the adapted tip was not recorded.

## Install

Claude Desktop takes a skill only as a ZIP file with one folder `tidy-context` at its root and `SKILL.md`
inside it. The release page of the repository offers `tidy-context-skill-<version>.zip` built that way. To
build it yourself from a checkout: `python3 tools/build_skill_zip.py` (Windows: `python`).

German app: Einstellungen > Anpassungen > Skills > Hinzufügen > Skill hochladen (menu names as seen in the
German app; the English menu names were not checked).

## What works and what does not

- The skill runs in a cloud environment of the provider, not on your computer. Python 3 was available there
  as `python3`.
- **No transcript measurement.** The transcript files that `measure --transcript` reads are written by
  Claude Code on your computer; the skill runs in the cloud environment and has no such file, so this was not
  testable there. Pass a number with `--tokens` only if the app shows one; otherwise the agent says that it
  cannot measure and uses the rough fallback of about 90 messages. It must not invent a number.
- `/compact` is a Claude Code command; the agent noted that it does not exist in the desktop app. The agent
  adapted the tip by itself in the run above; pass `--compact-command` with what the app really offers.
- State (`~/.tidy-context/`) is written inside that cloud environment. Whether it survives from one chat to
  the next, and so whether the one-tip-per-cycle rule holds across chats, was not checked.
- Token use: according to the provider's help center, running code and creating files use more of the limit
  than normal chats; how much was not measured.
