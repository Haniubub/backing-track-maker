# Architecture

Universal backing track engine: configuration-driven music generation
without AI libraries (Markov chains and deterministic rules only).
One pipeline turns YAML genre profiles and MIDI grooves into fully
mastered WAV files (rendered in REAPER).

## Pipeline

    config/test_cases.yaml -> genres.load_genre -> arrange.build_track
        -> midi_out.write_track_files (MIDI tracks + groove segments)
        -> render.render (REAPER headless -> WAV)
        -> master.master_track (ffmpeg loudnorm, -14 LUFS)

## Modules (src/)

| Module | Responsibility |
|---|---|
| model.py | NoteEvent (frozen dataclass, ticks) |
| cells.py | Rhythm cells per beat (rest/sustain/downpm/updown/gallop/revgallop/triplet) |
| markov.py | Generic Markov chain: weights, restrict(), with_chord_boost() |
| theory.py | Note names to MIDI, scales (MODES), instrument ranges (RANGES), clamp_to_range() |
| modes.py | Loads and validates config/modes.yaml (intervals, characteristic degrees, cadence degrees) |
| harmony.py | Chord progression (progression_degree), chord tones from the scale, keys accompaniment |
| genres.py | Loads and validates config/genres/*.yaml |
| groove_analysis.py | kick_beats()/snare_beats() from drum MIDI |
| riff.py | Riff generator: vocabulary, motif, chord coupling, cadence, voicing, jitter |
| bass.py | Derives the bass from the guitar root notes (exact/beat) |
| groove_builder.py | Generates original drum grooves from config/grooves.yaml |
| arrange.py | Song structure: sections with length, instrumentation, groove, progression |
| midi_out.py | MIDI serialization, chaining groove segments, drum fills (snare/tom roll) + crash accents every 4 bars |
| render.py | Fills the RPP template + renders headless in REAPER |
| master.py | Loudness mastering to -14 LUFS (ffmpeg two-pass, linear) |
| batch.py | Pipeline orchestration over config/test_cases.yaml |

## Musical rules (all covered by pytest)

1. No tritone leaps (6 semitones) in the pitch sequence
2. Cadence at the end of a phrase: mode-specific approach note (modes.yaml cadence_degrees)
3. The melody follows the chord progression bar by bar (with_chord_boost)
4. Kick syncopation: cell weights cells_on_kick/cells_off_kick
5. Snare backbeat: cells_on_snare (guitar plays on 2 and 4)
6. Phrase contour: beat_velocity (beats 1 and 3 accented)
6b. Rhythm-pitch coupling: accented hits (down) pull toward chord tones and
    the root, unaccented hits (up) pull toward passing tones. The rule is
    modal (in code); the genre sets its strength: pitch_accent_coupling (0-1)
7. Determinism: same seed -> bit-identical events
8. Scale fidelity: every note lies in the mode's scale and within the instrument's range

## Configuration (YAML only)

- config/modes.yaml: scales, characteristic degrees, cadence degrees
- config/genres/*.yaml: complete genre profile including arrangement (song structure)
- config/grooves.yaml: original drum grooves (new groove = new section)
- config/test_cases.yaml: production matrix (root x bpm x genre x mode x seed)

Adding a genre = a new file in config/genres/. No code.
Adding a groove = a section in config/grooves.yaml, then
`python -m src.groove_builder`.

## REAPER templates (sound classes)

A template's sound is its plugin state (VST blocks in base64). It is built
in REAPER, not in code. Planned classes (one file templates/<name>.RPP per
class):

| Template | Genres | Instruments |
|---|---|---|
| metal (existing) | the 10 metal genres | distorted guitar (Emissary), MT Power drums |
| crunch | rock, blues, country, surf | clean/crunch amp |
| funk | funk, soul | clean guitar + piano/electric piano, different drum kit |
| electronic | synthwave, ambient | synth pads, electronic drums |
| acoustic | ballad, country | acoustic guitar |

Rules:
- Every new template starts as a COPY of metal.RPP (open, "Save as",
  then swap plugins), so track names, item paths and render settings stay
  identical.
- Always use the exact spelling .RPP (no fallback in code).
- The genre profile selects the template via the `template` field (default
  "metal"); render.py raises a clear error if the file is missing.

## License

See docs/LICENSING.md (all drum patterns are original).
