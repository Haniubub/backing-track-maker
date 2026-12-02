# Backing Track Maker

**Backing tracks from music theory, not from an AI model.**

The engine composes complete backing tracks with guitar riffs, bass, keys, drums and song structure, following explicit musical rules. It renders them to fully mastered WAV files at -14 LUFS. Every note is traceable: it follows from scale, chord progression, rhythm and a seed.

## Why no AI model

- **No training data, no watermarks.** The music comes from rules and Markov chains, not from a trained model. The output is not AI-generated content.
- **Unlimited tracks.** Root × tempo × genre × mode × seed: every new seed produces a new track.
- **Reproducible.** Same seed, bit-identical notes.
- **Configurable without code.** Genres, scales and grooves are YAML. A new genre is a new file.

## What the engine does

- 27 genre profiles, from ambient through blues and funk to thrash
- 9 modes: Ionian, Dorian, Phrygian, Mixolydian, Aeolian, harmonic minor, Phrygian dominant, Lydian dominant, Hungarian minor
- Song structure built from sections such as intro, verse, chorus, break and outro, each with its own instrumentation, groove and chord progression
- 9 original drum grooves with fills and crash accents
- Headless rendering in REAPER, loudness mastering with ffmpeg

## Music theory as a rule set

Riffs are drawn from weighted Markov chains over rhythm cells and pitches. The rules define what is allowed. Every rule is covered by pytest, 127 tests in total.

- **Scale fidelity:** every note lies in the mode's scale and within the instrument's range.
- **Chord awareness:** the melody follows the chord progression bar by bar.
- **Cadence:** phrases end on a mode-specific approach note.
- **Voice leading:** no tritone leaps.
- **Rhythm follows the drums:** syncopation against the kick, guitar hits on the snare (beats 2 and 4).
- **Accents:** strong beats pull toward chord tones, weak beats toward passing tones.

Modules and rules in detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Pipeline

```
config/test_cases.yaml -> load genre profile -> build song structure and parts
  -> write MIDI tracks -> REAPER renders headless -> ffmpeg masters to -14 LUFS
```

## Quick start

```bash
pip install mido PyYAML pytest
python3 -m pytest -q                  # 127 tests, plus 1 render smoke test that needs REAPER
python3 -m src.groove_builder         # regenerate the original drum grooves
REAPER_PATH="/Applications/REAPER.app/Contents/MacOS/reaper" python3 -m src.batch
```

Output: `out/*.wav`, one fully mastered track per entry in `config/test_cases.yaml`. With REAPER installed, a track takes about one minute.

## Requirements for rendering

- Python 3.10 or newer
- REAPER and ffmpeg
- The freeware plugins used in the templates: MT Power Drum Kit 2, Ample Guitar M Lite, Ample Bass P Lite, Ignite Emissary and NadIR

Commercial use of rendered tracks is subject to the licenses of these plugins, see [docs/LICENSING.md](docs/LICENSING.md).

## Project structure

- `src/` – engine
- `config/` – modes, genres, grooves and production matrix (all YAML)
- `grooves/` – original drum grooves (MIDI)
- `templates/` – REAPER templates: metal, crunch, funk, acoustic
- `tests/` – pytest
- `docs/` – architecture, specs, research, license check

## License

All rights reserved, see [LICENSE](LICENSE).
