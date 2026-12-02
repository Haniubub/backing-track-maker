# Backing Track Maker

**Backing Tracks aus Musiktheorie statt aus einem KI-Modell.**

Die Engine komponiert komplette Backing Tracks mit Gitarren-Riffs, Bass, Keys, Drums und Songform nach expliziten musikalischen Regeln. Sie rendert sie zu fertig gemasterten WAV-Dateien auf -14 LUFS. Jeder Ton ist nachvollziehbar: Er folgt aus Skala, Akkordfolge, Rhythmus und einem Seed.

## Warum kein KI-Modell

- **Keine Trainingsdaten, keine Wasserzeichen.** Die Musik entsteht aus Regeln und Markov-Ketten, nicht aus einem trainierten Modell. Die Ausgabe ist kein KI-generierter Inhalt.
- **Unbegrenzt viele Tracks.** Grundton × Tempo × Genre × Modus × Seed: Jeder neue Seed ergibt einen neuen Track.
- **Reproduzierbar.** Gleicher Seed, bitgleiche Noten.
- **Steuerbar ohne Code.** Genres, Skalen und Grooves sind YAML. Ein neues Genre ist eine neue Datei.

## Was die Engine kann

- 27 Genre-Profile von Ambient über Blues und Funk bis Thrash
- 9 Modi: Ionisch, Dorisch, Phrygisch, Mixolydisch, Äolisch, Harmonisch Moll, Phrygisch-Dominant, Lydisch-Dominant, Ungarisch Moll
- Songform aus Abschnitten wie Intro, Verse, Chorus, Break und Outro, jeder mit eigener Besetzung, eigenem Groove und eigener Akkordfolge
- 9 eigene Drum-Grooves mit Fills und Crash-Akzenten
- Headless-Rendering in REAPER, Loudness-Mastering mit ffmpeg

## Musiktheorie als Regelwerk

Riffs entstehen aus gewichteten Markov-Ketten über Rhythmuszellen und Tonhöhen. Die Regeln legen fest, was davon erlaubt ist. Jede Regel ist mit pytest abgesichert, insgesamt 127 Tests.

- **Skalentreue:** Jeder Ton liegt in der Modus-Skala und im Tonumfang des Instruments.
- **Akkordbezug:** Die Melodie folgt Takt für Takt der Akkordfolge.
- **Kadenz:** Phrasen enden auf einem modusspezifischen Anlauf-Ton.
- **Stimmführung:** keine Tritonus-Sprünge.
- **Rhythmus folgt den Drums:** Synkopen zur Kick, Gitarrenanschläge auf der Snare (2 und 4).
- **Betonung:** Schwere Zählzeiten ziehen Akkordtöne, leichte Zählzeiten Durchgangstöne.

Details zu Modulen und Regeln: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Pipeline

```
config/test_cases.yaml -> Genre-Profil laden -> Songform und Spuren bauen
  -> MIDI-Spuren schreiben -> REAPER rendert headless -> ffmpeg mastert auf -14 LUFS
```

## Schnellstart

```bash
pip install mido PyYAML pytest
python3 -m pytest -q                  # 127 Tests, dazu 1 Render-Smoke-Test, der REAPER braucht
python3 -m src.groove_builder         # eigene Drum-Grooves neu erzeugen
REAPER_PATH="/Applications/REAPER.app/Contents/MacOS/reaper" python3 -m src.batch
```

Ergebnis: `out/*.wav`, ein fertig gemasterter Track pro Eintrag in `config/test_cases.yaml`. Mit REAPER dauert ein Track etwa eine Minute.

## Voraussetzungen für das Rendern

- Python 3.10 oder neuer
- REAPER und ffmpeg
- Die Freeware-Plugins aus den Templates: MT Power Drum Kit 2, Ample Guitar M Lite, Ample Bass P Lite, Ignite Emissary und NadIR

Für die kommerzielle Nutzung gerenderter Tracks gelten die Lizenzen dieser Plugins, siehe [docs/LICENSING.md](docs/LICENSING.md).

## Projektstruktur

- `src/` – Engine
- `config/` – Modi, Genres, Grooves und Produktionsmatrix (alles YAML)
- `grooves/` – eigene Drum-Grooves (MIDI)
- `templates/` – REAPER-Vorlagen: metal, crunch, funk, acoustic
- `tests/` – pytest
- `docs/` – Architektur, Specs, Recherche, Lizenz-Check

## Lizenz

Alle Rechte vorbehalten, siehe [LICENSE](LICENSE).
