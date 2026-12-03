# tidy-context

Gewohnheiten und ein kleiner Helfer, die in langen KI-Chats auf weniger Eingabe-Token zielen. Das Paket
enthält nur die Gewohnheiten, die in einem kurzen A/B-Test eine Token-Verringerung gezeigt haben, dazu eine
Kostenregel, und gibt dem Agenten einen einfachen Hinweis, den Chat zu verdichten, wenn er lang wird.

Bis zu 90 % weniger Eingabe-Tokens, wenn lange Texte durch eine kurze Fassung ersetzt werden: im Kurztest −88 % bei einer aufgeblähten Regeldatei und −98 % bei einem Unteragenten-Auftrag mit Kurzpaket statt ganzem Verlauf.

Zu diesem Satz: Kurztest von consilom, 02.12.2026, claude-haiku-5-5, je ein Lauf, Testgerüst. Beide Fälle
sind konstruiert. Erstens eine Regeldatei mit eingebauten Dopplungen (7.552 auf 878 Token; die Dopplung
wurde absichtlich eingebaut, gemessen wird also das Streichen, keine Gewohnheit). Zweitens ein Prüfauftrag
an einen Unteragenten, der in einem Lauf den ganzen Verlauf (121.126 Zeichen), im anderen ein
Kurzpaket von 296 Zeichen erhielt (136.469 auf 2.064 Token, gleiche 3 von 3 Befunde). In einem
Verhaltenstest derselben Reihe brauchte der Unteragent mit Skill mehr Token als der ohne (12.744 gegen
2.760). Die Zahlen sagen nichts über Kosten, über eine ganze Sitzung oder über echte Dateien, bei denen der
Effekt kleiner ist; dafür wird keine Zahl genannt. Für Ihren Einsatz wird keine Ersparnis zugesagt.

Kompatibilität: entwickelt für Hermes (Plugin und Skill) und für Agenten, die einen Skill laden können. Das
Hermes-Plugin braucht Hermes 0.22.3 oder neuer (der Hook `post_compaction` existiert vorher nicht; geprüft im
Hermes-Quelltext von v0.21.6, v0.22.2 und v0.22.3). Getestet mit Version 0.2.1 am 03.12.2026, je ein Lauf:
Hermes 0.23.5 (Terminal und Desktop-App), Claude Code unter Linux und unter Windows, Claude Desktop (Upload und
ein Skriptlauf). Die Versionen 0.2.2 und 0.2.3 haben danach Texte und Metadaten geändert und wurden mit einem
Modell nicht erneut getestet. Codex ist ungetestet. Betriebssysteme: das Plugin lief nur unter Linux; Windows und
macOS sind für das Plugin ungetestet. Das Skill-Skript wurde einmal unter Windows versucht (Version 0.2.1,
Claude Code); macOS ist ungetestet.

English version: [README.md](README.md). Dies ist Version 0.2.3 (Änderungen: [CHANGELOG.md](CHANGELOG.md)).

## Zwei Teile, getrennt benannt

| Teil | Ort | Was es ist |
| --- | --- | --- |
| Hermes-Plugin | `hermes/tidy-context/` | Code, der in Hermes läuft: 3 Hooks, 1 Werkzeug, 1 Slash-Befehl. Katalogeintrag und Plugin-Manifest beschreiben nur diesen Teil |
| Agenten-Skill | `skills/tidy-context/` | Anweisungen für einen Agenten (Hermes, Claude Code, Claude Desktop) und das Skript `scripts/tidy_context.py`, das der Agent auf Wunsch ausführt. Läuft auch ohne Plugin |

Beide Teile enthalten denselben Kern (`core/tidy_context_core/`, byte-identisch kopiert, geprüft mit
`tools/vendor.py --check`).

## Die 4 Gewohnheiten und 1 Kostenregel

Kurztests von consilom vom 02.12.2026 (claude-haiku-5-5, ein bis zwei Läufe je Test, überwiegend Testgerüst
statt vollständiger Sitzung). Sie zeigen, dass ein Mechanismus wirkt; sie sind weder Zusage noch Prognose.
Token sind nicht Kosten: preisgewichtet (Annahme nach Listenpreisverhältnis, Faktoren in
`docs/messungen.md`) fällt die Verringerung teils deutlich kleiner aus oder entfällt.

| Gewohnheit | Kurztest |
| --- | --- |
| Dauertexte schlank halten (Systemprompt, Regeldateien). Skills prüfen: jeder installierte Skill kostet in jedem Chat Token | Rechenbeispiel: eine Beispieldatei mit eingebauten Dopplungen, 7.552 auf 878 Token; gemessen wird das Streichen der Dopplung, keine Gewohnheit; ein Lauf |
| Unteragenten ein Kurzpaket geben, nicht den Verlauf | konstruierter Gegensatz (ganzer Verlauf gegen Paket von 296 Zeichen): 136.469 gegen 2.064 Token, gleiche Befunde; im Verhaltenstest mit Skill brauchte der Unteragent mehr (12.744 gegen 2.760 Token); je ein Lauf |
| Bewusst verdichten, solange eine Aufgabe weiterläuft | die nächsten acht Züge 24 % und 33 % weniger Token einschließlich Verdichtungsaufruf; Testgerüst mit nachgebildeter Verdichtung, nicht mit dem eigenen `/compress` oder `/compact` des Werkzeugs gemessen; zwei Läufe |
| Eigene Spar-Schalter des Werkzeugs nutzen, mit Vorsicht | echtes Hermes, bewusst niedrige Testwerte, zwei Läufe. Lauf 1: 71 % weniger Token, aber Ausgabe etwa 2,2-fach, Laufzeit etwa 4-fach, preisgewichtet nur etwa 4 % weniger. Lauf 2 (Werte als `SCHLUESSEL_n = Wert` geschrieben): 63 % weniger Token, aber alle 6 Werte gingen verloren, preisgewichtet 36 % mehr |
| Regel: Modell nicht mitten im Chat wechseln | der Prompt-Cache wird neu geschrieben; preisgewichtet kosten die nächsten Züge etwa das Doppelte; keine Ersparnis behauptet, ein Lauf |

Grenzen: kleine Stichprobe, ein Modell, überwiegend ein Testgerüst statt einer vollen Agenten-Sitzung. Alle
Werte und Grenzen: `skills/tidy-context/references/measures.md` und `docs/messungen.md`. Das Testgerüst
gehört nicht zu diesem Repository. Fünf weitere Gewohnheiten (früh übergeben, gezielt lesen, keine
Screenshots, Zwischenstand-Datei, Skript statt Modelllauf) wurden getestet, haben nicht bestanden und
gehören nicht zum Paket.

## Was es tut

- Skill (`skills/tidy-context/`): die Gewohnheiten oben als Anleitung für den Agenten. Die Messwerte stehen in
  `references/measures.md`; der Agent soll sie Ihnen nicht als Ersparnis nennen.
- Misst die Prompt-Größe (echte Verbrauchszahlen, wenn das Werkzeug sie liefert; Claude-Code-Transkripte;
  eine Zeichenschätzung nur als letzter Ausweg).
- Wird ein Chat lang: ein Hinweis je Zyklus, ihn jetzt mit dem Befehl des Werkzeugs zu verdichten (Hermes
  `/compress <Fokus>`, Claude Code `/compact <was bleiben muss>`, Codex `/compact`). Den Befehl tippt der
  Nutzer; von selbst passiert nichts.
- Hermes-Plugin: gibt diesen Hinweis automatisch und listet die eigenen Spar-Schalter von Hermes
  (`/tidy-context switches`, nur lesend).
- Sicherung, keine Ersparnis: eine Übergabe-Datei für den bewussten Neustart in einem neuen Chat. Die
  Verdichtung verliert Details; die Datei sichert sie (fünf Überschriften, Zugangsdaten-Scan, der Mustername
  und Zeile meldet, nie den Wert). Angeboten nur bei einem Themenwechsel.
- Braucht nur Python 3.9+ (Standardbibliothek). Kein Konto, kein Netz, kein eigener Modellaufruf, keine Telemetrie.

## Was es nicht tut

- Es verdichtet Ihren Chat nicht selbst und ändert keine Konfiguration. Es sagt Agent und Nutzer, was zu tun ist.
- Es verspricht keine Höhe der Ersparnis.
- Der Zugangsdaten-Scan kennt nur seine eingebauten Muster. Er findet keine personenbezogenen Daten und keine Geschäftsgeheimnisse.
- Noch kein Claude-Code-Plugin und keine Codex-Hooks (geplant, ungetestet).

## Was es liest, schreibt und sendet

Kurzfassung: Nichts verlässt Ihren Rechner. Die Einzelheiten, damit Sie vor der Installation prüfen können. Alles
ist in diesem Repository nachlesbar; die Dateinamen sind die echten, geprüft in einem isolierten Hermes-Home am
03.12.2026 (Hermes main und v0.22.3).

**Beide Teile**

- Netzwerk: keines. Keine Telemetrie, keine Shell-Befehle, keine Hintergrundprozesse, keine gespeicherten
  Zugangsdaten, keine Abhängigkeiten außer der Python-Standardbibliothek, kein Selbst-Update. Ihr Werkzeug sendet
  Ihren Chat wie bisher an Ihren Modellanbieter; das Paket fügt keinen Empfänger hinzu.
- Es schreibt nie in die Konfiguration Ihres Werkzeugs und verdichtet nichts selbst.

**Hermes-Plugin** (`hermes/tidy-context/`)

- Hooks. `post_api_request`: liest die Token-Zahlen des Aufrufs, den Modellnamen, die Oberfläche und die
  Nachrichtenzahl (keinen Nachrichtentext). `pre_llm_call`: liest nur im Arbeitsspeicher die aktuelle
  Nutzernachricht und den Verlauf, um deren Länge zu schätzen, wenn keine echten Token-Zahlen vorliegen (davon
  wird nichts gespeichert); kann für diesen Zug einen Anweisungsblock als Zusatzkontext zurückgeben (den Hinweis;
  höchstens 2 je Verdichtungskette; nie in Cron-, Kanban-, Delegations- oder Fork-Läufen; Modus `off` und `log`
  geben nichts zurück). `post_compaction`: aktualisiert Zähler, nachdem Hermes verdichtet hat.
- Werkzeug `tidy_context_finish` (erreicht das Modell erst nach `hermes tools enable`, siehe unten): liest eine
  `.md`-Übergabe-Datei unterhalb des Übergabe-Ordners (Pfadprüfung, Verweise nach außen abgelehnt,
  Größenlimit) und sucht darin nach Zugangsdaten-Mustern; gemeldet werden Mustername und Zeile, nie der Wert.
  Die Übergabe-Datei schreibt der Agent selbst mit seinem Datei-Werkzeug, nicht das Plugin.
- Slash-Befehl `/tidy-context`: `status`, `latest` (Pfad der neuesten Übergabe-Datei) und `switches` (listet
  Hermes' eigene Sparschalter, die aus sind).
- Gelesen außerhalb der eigenen Daten: die Verdichtungs-Einstellungen aus der `config.yaml` von Hermes (über den
  schreibgeschützten Leser von Hermes), die eigenen Einstellungen (`plugins.entries.tidy-context.settings`) und,
  nur wenn Sie eine angeben, `instruction_file`.
- Geschrieben wird ausschließlich unter `<HERMES_HOME>` (also je Profil), nichts im Plugin-Ordner:
  - `plugin-data/tidy-context/events.log` (und `events.log.1`): JSON-Zeilen mit Zeit, Fassungskennung,
    Ereignisname, Sitzungskennung, Oberfläche, Token-Zahlen, Schwellen und Pfad einer Übergabe-Datei; kein
    Nachrichtentext; Fehlerzeilen enthalten den Fehlertext. Einmal bei 1 MB rotiert, nicht nach Alter gelöscht.
    Dieselben Zeilen gehen auch an den Python-Logger `tidy_context` (Stufe info); wohin Hermes ihn leitet, hängt
    von dessen Logging ab (von uns nicht geprüft).
  - `plugin-data/tidy-context/handovers/`: die Übergabe-Dateien, die der Agent schreibt (Standardordner,
    Einstellung `handover_dir`). Sie können Inhalte aus Ihrem Chat enthalten, auch personenbezogene.
  - `plugin-data/agent-plugin-tidy-context-<Hash>/state.json`: geschrieben über den Plugin-Zustand von Hermes.
    Je Sitzung: Kettenkennung, Hinweis-Stand, letzte Token-Zahlen, Nachrichtenzahl, Kontextlänge; nach einer
    Übergabe zusätzlich Thema und Kurzfassung. Einträge, die 30 Tage nicht gesehen wurden, werden nicht mehr
    geladen und fallen beim nächsten Speichern weg. Den Ordnernamen vergibt Hermes.
  - Diese Ordner überleben `hermes plugins remove` (ausprobiert: beide Ordner lagen danach noch da) und laut
    Hermes-Dokumentation auch `hermes plugins update` (von uns nicht ausprobiert). Siehe Deinstallation.

**Agenten-Skill** (`skills/tidy-context/`)

- Der Agent liest `SKILL.md` und `references/` und führt auf Wunsch `scripts/tidy_context.py` aus (`status`,
  `measure`, `offer`, `check`, `finish`, `latest`, `version`). Kein Netzwerk.
- Gelesen: eine Transkript-Datei, deren Pfad ihm genannt wird (Claude Code: die `.jsonl`-Datei des Chats unter
  `~/.claude/projects/`; ausgewertet werden nur die Verbrauchszahlen), eine optionale `config.json`
  (`$TIDY_CONTEXT_CONFIG` oder `~/.tidy-context/config.json`) und die Übergabe-Datei wie oben.
- Geschrieben wird unter `~/.tidy-context/` (oder `$TIDY_CONTEXT_HOME`): `state.json` (dieselben Zähler je
  Sitzung wie oben), `events.log`, `handovers/`.

## Installation

Der Skill ist der Ordner `skills/tidy-context/`. Releases ab 0.2.2 enthalten ihn als fertiges ZIP,
`tidy-context-skill-<Version>.zip` (ein Ordner `tidy-context` an der Wurzel, darin `SKILL.md`), auf der
[Releases-Seite](https://github.com/consilom-ai/tidy-context/releases). Selbst bauen:
`python3 tools/build_skill_zip.py` (Windows: `python tools/build_skill_zip.py`); das Skript nutzt nur die
Standardbibliothek und schreibt `dist/tidy-context-skill-<Version>.zip` aus dem eingecheckten Stand.
Welches Python: `python3` unter Linux und macOS, unter Windows meist `python` (dort ist `python3` oft nur ein
Platzhalter des Microsoft Store, der scheitert).

### Installation: Claude Desktop

Claude Desktop nimmt Skills nur als ZIP-Upload. `tidy-context-skill-<Version>.zip` herunterladen, dann in der
App: Einstellungen > Anpassungen > Skills > Hinzufügen > Skill hochladen (Menünamen der deutschen App, dort
gesehen). Der Skill läuft dann in der Cloud-Umgebung des Anbieters: Er kann das Skript ausführen, aber einen
Chat dort nicht aus einem Transkript messen (es gibt keine Transkript-Datei); siehe
`skills/tidy-context/references/claude-desktop.md`.

### Installation: Claude Code (Linux, macOS)

Den Ordner `skills/tidy-context/` (oder das entpackte ZIP) nach `~/.claude/skills/tidy-context/` kopieren, für
alle Projekte, oder nach `.claude/skills/tidy-context/` in einem Projekt. Claude Code lädt ihn, wenn die
Beschreibung passt, oder auf Anfrage. In Claude Code misst der Skill den Chat aus dem Transkript.

### Installation: Claude Code unter Windows (PowerShell)

```
$skills = "$env:USERPROFILE\.claude\skills"
New-Item -ItemType Directory -Force $skills | Out-Null
Expand-Archive -Path .\tidy-context-skill-0.2.3.zip -DestinationPath $skills
python "$skills\tidy-context\scripts\tidy_context.py" status
```

`python` verwenden, nicht `python3`. Der Skill-Text sagt dem Agenten, bei einem Fehler den anderen Namen zu
versuchen. Diese Zeilen sind aus der Dokumentation geschrieben und von den Autoren nicht unter Windows
ausgeführt worden; die frühere Version 0.2.1 wurde einmal unter Windows ausprobiert (Befund: `python3` fehlt,
siehe CHANGELOG). Einzelheiten: `skills/tidy-context/references/claude-code.md`.

### Installation: Hermes

Plugin (automatischer Hinweis) und Skill. Im Terminal, in dem Profil, in dem es laufen soll:

```
hermes plugins install 'https://github.com/consilom-ai/tidy-context#hermes/tidy-context' --enable
```

Das Plugin braucht Hermes 0.22.3 oder neuer. Eine Version festlegen: `--ref <Commit oder Tag>` ergänzen (getestet mit einem Commit-Hash). In der
Desktop-App kommt dieselbe Adresse unter Capabilities > Plugins > Install from Git (nach der
Hermes-Dokumentation, von uns nicht geprüft). Oder `hermes/tidy-context/` nach
`<HERMES_HOME>/plugins/tidy-context/` kopieren und

```
hermes plugins enable tidy-context
hermes tools enable tidy-context --platform cli     # nur für das optionale Übergabe-Werkzeug nötig
```

Einzelheiten, Einstellungen, der Befehl `/tidy-context` und was nach einer Verdichtung geschieht (ein zweiter
Hinweis ist möglich, so gewollt): `skills/tidy-context/references/hermes.md`.

### Deinstallation

Hermes-Plugin (am 03.12.2026 in einem isolierten Home ausprobiert):

```
hermes plugins disable tidy-context     # behält die Dateien, stoppt die Hooks
hermes plugins remove tidy-context      # löscht den Plugin-Ordner
```

Hermes behält die Daten des Plugins mit Absicht (sie überleben `remove`, laut Hermes-Dokumentation auch `update`). Wollen Sie sie ebenfalls
löschen, entfernen Sie `<HERMES_HOME>/plugin-data/tidy-context/` und
`<HERMES_HOME>/plugin-data/agent-plugin-tidy-context-*/` selbst (vorher die Übergabe-Dateien lesen, falls Sie sie
noch brauchen). Skill: den Ordner `tidy-context` aus Ihrem Skill-Ordner löschen (`~/.claude/skills/` oder
`.claude/skills/`), dazu `~/.tidy-context/`, wenn Sie das Skript benutzt haben.

### Kommandozeile (aus einem Checkout)

```
python3 -m pip install .            # oder ohne Installation: PYTHONPATH=core python3 -m tidy_context_core status
tidy-context status
tidy-context measure --tokens <Zahl, die das Werkzeug zeigt> --context-length <Fenster des Modells>
tidy-context offer --transcript <Claude-Code-Transkript> --compact-command "/compact <was bleiben muss>"
```

## Bisher getestet (02.12. und 03.12.2026)

- Unit-Tests (Kern, Kommandozeile, Skill-Ordner, Hermes-Adapter mit Attrappen-Kontext).
- `hermes plugins validate` besteht unter Hermes 0.23.5.
- Lauf in einem echten Hermes 0.23.5 (eigenes Home, lokale Modell-Attrappe) mit Version 0.1.0: Messen,
  Angebot im zweiten Zug, Werkzeugaufruf über die Werkzeugsuche von Hermes, Dateiprüfung, Statusbefehl.
  Siehe `docs/belege-s3.md`.
- Kurze A/B-Tests der Gewohnheiten (siehe Tabelle oben).
- 03.12.2026, Version 0.2.3 (isolierte Hermes-Homes, erfundene Verbrauchszahlen, kein Modell): `hermes plugins
  doctor` und `hermes plugins validate` laufen auf Hermes main durch; mit Hermes v0.22.3 lädt das Plugin,
  registriert 3 Hooks und 1 Werkzeug und schreibt sein Log unter `plugin-data/tidy-context/`; bei für einen Test gesenkter
  Untergrenze meldet der Doctor von v0.21.6 den unbekannten Hook `post_compaction`, deshalb liegt die Untergrenze
  bei 0.22.3.
  `plugin-data` folgt `HERMES_HOME` und überlebt `hermes plugins remove`.
- 03.12.2026, Version 0.2.1, ein Lauf je Fall, Ergebnisse in `skills/tidy-context/references/measures.md`:
  Hermes 0.23.5 im Terminal und in der Desktop-App (Hinweis einmal, Messung aus echten Verbrauchszahlen);
  Claude Code unter Linux (Skill lädt von selbst, Transkript gemessen, Hinweis gegeben); Claude Code unter
  Windows (`python3` fehlt, siehe CHANGELOG); Claude Desktop (ZIP-Upload angenommen, Skript lief, keine
  Transkript-Messung möglich). In diesen Läufen nannte der Agent teils Sparmengen und Schwellen, die das
  Werkzeug nicht angibt; Version 0.2.2 ändert dafür den Skill-Text.
- Unit-Tests von 0.2.2 (einschließlich ZIP-Bau).

Noch nicht getestet: die Versionen 0.2.2 und 0.2.3 mit einem echten Modell (ihre Textänderungen sind in ihrer
Wirkung auf das Verhalten des Agenten ungetestet), das Plugin unter Windows und macOS, Codex.

## Aufbau

```
core/tidy_context_core/    der Kern, einzige Quelle
hermes/tidy-context/       Hermes-Plugin (enthält eine geprüfte Kopie des Kerns)
skills/tidy-context/       Agent-Skill (enthält eine geprüfte Kopie des Kerns in scripts/)
tools/vendor.py           kopiert den Kern in die Anschlüsse; --check prüft Byte-Gleichheit
tools/build_skill_zip.py  baut das Skill-ZIP für Claude Desktop (reproduzierbar, nur Standardbibliothek)
tests/                    Unit-Tests und eine Modell-Attrappe für Offline-Läufe des Adapters
```

## Entwicklung

```
python3 -m venv .venv && .venv/bin/pip install pytest
.venv/bin/python -m pytest -q tests
python3 tools/vendor.py        # nach Änderungen an core/
python3 tools/build_skill_zip.py --verify dist/tidy-context-skill-<Version>.zip   # neu bauen und vergleichen
```

## Herausgeber, Lizenz, Haftung

**Herausgeber:** consilom GmbH, Oberlehrer-Schmid-Weg 2, 82327 Tutzing. Impressum: https://www.consilom.com/impressum/.
Lizenz: MIT (LICENSE), © 2026 consilom GmbH. Fragen und Fehler als GitHub-Issue, bitte ohne Zugangsdaten
oder Chatinhalte. Datenschutz: https://www.consilom.com/datenschutz/ und Hinweise von GitHub.
Repository: https://github.com/consilom-ai/tidy-context

**Haftung:** Nutzung auf eigene Verantwortung. Unentgeltlich und ohne Gewähr (siehe LICENSE). Soweit gesetzlich
zulässig, haftet consilom nur für Vorsatz und grobe Fahrlässigkeit; Haftung für Verletzung von Leben, Körper,
Gesundheit, nach zwingendem Recht und bei arglistig verschwiegenen Mängeln bleibt unberührt. Der
Zugangsdaten-Scan erkennt nur bekannte Muster, keine personenbezogenen Daten, keine Geschäftsgeheimnisse.
Lesen Sie eine Übergabe-Datei, bevor Sie sie weitergeben oder ablegen.

**Datenschutz:** Das Paket sendet nichts an consilom oder Dritte: keine Telemetrie, keine Netzwerkaufrufe, kein
eigener Modellaufruf. Ihr Werkzeug sendet Ihren Chat wie bisher an Ihren Modellanbieter. Lokal gespeichert
werden Token-Zahlen und Sitzungskennungen; bei einer Übergabe zusätzlich Thema, Kurzfassung und die
Übergabe-Datei, die Inhalte aus Ihrem Chat enthalten kann, auch personenbezogene. Ablage: `~/.tidy-context/` (Skript)
bzw. `<HERMES_HOME>/plugin-data/` (Hermes-Plugin, genaue Dateien unter „Was es liest, schreibt und sendet“). Verantwortlich dafür sind Sie: nicht in öffentliche
Repositories, Cloud-Ordner oder Tickets legen; zum Löschen den Ordner entfernen.

**Marken:** Hermes Agent ist ein Produkt von Nous Research, Inc.; Claude und Claude Code sind Produkte von
Anthropic; Codex und OpenAI sind Bezeichnungen von OpenAI. Die Namen gehören ihren Inhabern und beschreiben
nur die Einsatzumgebung. Dieses Paket ist ein unabhängiges Projekt von consilom und wird von den genannten
Unternehmen weder entwickelt noch geprüft, empfohlen oder unterstützt.
