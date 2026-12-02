# Backing Track Maker

Konfigurationsgetriebene Engine, die komplette Backing Tracks erzeugt: von der Songform über Gitarren-Riffs, Bass, Keys und Drums bis zur gemasterten WAV-Datei auf -14 LUFS. Ohne KI-Bibliotheken: Die Musik entsteht aus Markov-Ketten und deterministischen musikalischen Regeln.

## So funktioniert es

```
config/test_cases.yaml -> Genre-Profil laden -> Songform und Spuren bauen
  -> MIDI-Spuren schreiben -> REAPER rendert headless -> ffmpeg mastert auf -14 LUFS
```

- **Genres als YAML:** 27 Genre-Profile von Ambient bis Thrash. Ein neues Genre ist eine neue YAML-Datei, kein Code.
- **Riffs aus Markov-Ketten:** Rhythmuszellen und Tonhöhen kommen aus gewichteten Markov-Ketten und sind an Akkordfolge, Kick und Snare gekoppelt.
- **Musikalische Regeln als Tests:** keine Tritonus-Sprünge, Kadenz am Phrasenende, Skalentreue, Snare-Backbeat und weitere. Jede Regel ist mit pytest abgesichert.
- **Deterministisch:** Gleicher Seed ergibt bitgleiche Noten.
- **Eigene Drum-Grooves:** 9 Grooves, erzeugt aus `config/grooves.yaml`.

Details zu Modulen und Regeln: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Schnellstart

```bash
pip install mido PyYAML pytest
python3 -m pytest -q                  # 127 Tests, dazu 1 Render-Smoke-Test, der REAPER braucht
python3 -m src.groove_builder         # eigene Drum-Grooves neu erzeugen
REAPER_PATH="/Applications/REAPER.app/Contents/MacOS/reaper" python3 -m src.batch
```

Ergebnis: `out/*.wav`, ein fertig gemasterter Track pro Eintrag in `config/test_cases.yaml` (Grundton × Tempo × Genre × Modus × Seed). Mit REAPER dauert ein Track etwa eine Minute.

## Voraussetzungen für das Rendern

- Python 3.10 oder neuer
- REAPER und ffmpeg
- Die Freeware-Plugins aus den Templates: MT Power Drum Kit 2, Ample Guitar M Lite, Ample Bass P Lite, Ignite Emissary und NadIR (siehe [docs/LICENSING.md](docs/LICENSING.md))

## Projektstruktur

- `src/` – Engine
- `config/` – Modi, Genres, Grooves und Produktionsmatrix (alles YAML)
- `grooves/` – eigene Drum-Grooves (MIDI)
- `templates/` – REAPER-Vorlagen: metal, crunch, funk, acoustic
- `tests/` – pytest
- `docs/` – Architektur, Specs, Recherche, Lizenz-Check

## Lizenz

Alle Rechte vorbehalten, siehe [LICENSE](LICENSE).
