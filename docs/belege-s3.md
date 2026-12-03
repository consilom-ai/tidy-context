# Belege: Hermes-Adapter im isolierten Lauf (02.12.2026)

Hinweis: Der Lauf fand vor der Umbenennung statt (Version 0.1.0). Die Namen von Plugin, Werkzeug und Befehl in
dieser Datei wurden nachträglich durch die heutigen ersetzt; Werte und Ergebnisse sind unverändert.

Aufbau: Hermes 0.23.5 (Commit a428f534) als frische Kopie in einem Wegwerf-Ordner, eigene Python-Umgebung
(`uv sync --frozen`, Python 3.14.9), eigenes HOME und HERMES_HOME. Als Modell diente `tests/fake_llm.py`
(lokal, 127.0.0.1, meldet 150.000 Prompt-Token je Antwort). Kein echtes Modell, kein Netz, kein laufender
Gateway, keine Anmeldedaten. Vorher/Nachher-Wächter über die echte Installation: "unverändert".

| Prüfung | Ergebnis (beobachtet) |
| --- | --- |
| `hermes plugins validate hermes/tidy-context` | "Validation passed", alle 15 Prüfungen grün, darunter declared tools/hooks, built-in tool collisions, security scan |
| Plugin geladen | Logzeile `loaded`, `tidy-context 0.1.0`, Modus `offer` |
| Messung | Nach dem 1. Aufruf `prompt_tokens 150000`, `context_length 200000`, `compress_at 150000` (aus der Hermes-Konfiguration gelesen) |
| Angebot | Im 2. Zug Logzeile `offered`, Auslöser `tokens`, 150.023, Schwelle 90.000 (Quelle `compaction_point`, 60 % von 150.000). Der Angebotstext steht in der Nutzernachricht des 2. Aufrufs (Marker `[tidy-context]` im Anfragelog gefunden, im 1. Aufruf nicht) |
| Werkzeug | `tidy_context_finish` steht nicht in der direkten Werkzeugliste (18 Werkzeuge), sondern hinter Hermes' Werkzeugsuche. Die Attrappe rief es über `tool_call` auf; der Angebotstext nennt diesen Weg |
| Dateiprüfung, Fehlerfall | Datei fehlte: Antwort `ok: false, error: File does not exist: ...` (ehrlicher Fehler) |
| Dateiprüfung, Erfolg | `ok: true`, 559 Bytes, Fortsetzungstext mit Dateipfad; Logzeile `finish`; im Ordner nur die Übergabe-Datei, nichts versendet |
| `/tidy-context` | Statusblock mit Build, Modus, Schwelle (120.000, Quelle fallback, da ohne Sitzung), Ordner, neueste Übergabe |
| `/tidy-context switches` | Liest `compression.*` schreibgeschützt; `threshold_tokens` und `proactive_prune_tokens`, `idle_compact_after_seconds` "off", `tail_mode` `lean` "on" |

Befund beim Test: Ein Plugin-Werkzeug erreicht das Modell erst, wenn sein Werkzeugsatz für die Plattform
aktiviert ist (`hermes tools enable tidy-context --platform cli`). Nur `hermes plugins enable` reicht nicht.
Das steht jetzt in README und `references/hermes.md`.

Nicht geprüft: Verhalten eines echten Modells, Desktop-Oberfläche, Messenger-Plattformen, Gateway-Betrieb,
mehrere Angebote über eine Komprimierung hinweg im echten Hermes (nur in den Unit-Tests).
