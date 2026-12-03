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

Kompatibilität: entwickelt für Hermes (Plugin und Skill) und für Agenten, die einen Skill laden können.
Getestet ist Hermes 0.23.5 (das Plugin lief dort in Version 0.1.0; spätere Versionen sind durch Unit-Tests
abgedeckt). Bei Claude Code ist nur das Lesen des Transkripts geprüft, Codex ist ungetestet.

English version: [README.md](README.md). Dies ist Version 0.2.1 (Änderungen: [CHANGELOG.md](CHANGELOG.md)).

## Die 4 Gewohnheiten und 1 Kostenregel

Kurztests von consilom vom 02.12.2026 (claude-haiku-5-5, ein bis zwei Läufe je Test, überwiegend Testgerüst
statt vollständiger Sitzung). Sie zeigen, dass ein Mechanismus wirkt; sie sind weder Zusage noch Prognose.
Token sind nicht Kosten: preisgewichtet (Annahme nach Listenpreisverhältnis, Faktoren in
`docs/messungen.md`) fällt die Verringerung teils deutlich kleiner aus oder entfällt.

| Gewohnheit | Kurztest |
| --- | --- |
| Dauertexte schlank halten (Systemprompt, Regeldateien) | Rechenbeispiel: eine Beispieldatei mit eingebauten Dopplungen, 7.552 auf 878 Token; gemessen wird das Streichen der Dopplung, keine Gewohnheit; ein Lauf |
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

- Skill (`skills/tidy-context/`): die Gewohnheiten oben als Anleitung für den Agenten, mit den Messwerten.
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

## Schnellstart

Skill: den Ordner `skills/tidy-context/` in den Skill-Ordner Ihres Agenten kopieren (zum Beispiel
`~/.claude/skills/` oder `~/.hermes/skills/`). Der Ordner läuft ohne Installation.

Kommandozeile (aus einem Checkout):

```
python3 -m pip install .            # oder ohne Installation: PYTHONPATH=core python3 -m tidy_context_core status
tidy-context status
tidy-context measure --tokens 150000 --context-length 200000
tidy-context offer --tokens 150000 --session demo --compact-command "/compact <was bleiben muss>"
```

Hermes-Plugin: `hermes/tidy-context/` nach `<HERMES_HOME>/plugins/tidy-context/` kopieren, dann

```
hermes plugins enable tidy-context
hermes tools enable tidy-context --platform cli     # nur für das optionale Übergabe-Werkzeug nötig
```

Einzelheiten, Einstellungen und der Befehl `/tidy-context`: `skills/tidy-context/references/hermes.md`.

## Bisher getestet (02.12.2026)

- Unit-Tests (Kern, Kommandozeile, Skill-Ordner, Hermes-Adapter mit Attrappen-Kontext).
- `hermes plugins validate` besteht unter Hermes 0.23.5.
- Lauf in einem echten Hermes 0.23.5 (eigenes Home, lokale Modell-Attrappe) mit Version 0.1.0: Messen,
  Angebot im zweiten Zug, Werkzeugaufruf über die Werkzeugsuche von Hermes, Dateiprüfung, Statusbefehl.
  Siehe `docs/belege-s3.md`.
- Kurze A/B-Tests der Gewohnheiten (siehe Tabelle oben).

Noch nicht getestet: ein echtes Modell, das dem Hinweistext von 0.2.1 folgt, die Hermes-Desktop-App,
Claude Code, Codex.

## Aufbau

```
core/tidy_context_core/    der Kern, einzige Quelle
hermes/tidy-context/       Hermes-Plugin (enthält eine geprüfte Kopie des Kerns)
skills/tidy-context/       Agent-Skill (enthält eine geprüfte Kopie des Kerns in scripts/)
tools/vendor.py           kopiert den Kern in die Anschlüsse; --check prüft Byte-Gleichheit
tests/                    Unit-Tests und eine Modell-Attrappe für Offline-Läufe des Adapters
```

## Entwicklung

```
python3 -m venv .venv && .venv/bin/pip install pytest
.venv/bin/python -m pytest -q tests
python3 tools/vendor.py        # nach Änderungen an core/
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
Übergabe-Datei, die Inhalte aus Ihrem Chat enthalten kann, auch personenbezogene. Ablage: `~/.tidy-context/`
bzw. `<HERMES_HOME>/plugin-data/tidy-context/`. Verantwortlich dafür sind Sie: nicht in öffentliche
Repositories, Cloud-Ordner oder Tickets legen; zum Löschen den Ordner entfernen.

**Marken:** Hermes Agent ist ein Produkt von Nous Research, Inc.; Claude und Claude Code sind Produkte von
Anthropic; Codex und OpenAI sind Bezeichnungen von OpenAI. Die Namen gehören ihren Inhabern und beschreiben
nur die Einsatzumgebung. Dieses Paket ist ein unabhängiges Projekt von consilom und wird von den genannten
Unternehmen weder entwickelt noch geprüft, empfohlen oder unterstützt.
