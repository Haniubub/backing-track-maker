# Roadmap

Consolidated plan. Principle: **listen first, then build** – every priority can
flip after a listening test. Musical facts belong in code, the
dosage in the genre YAML, every parameter with a neutral test (0 = bit-identical).

## Priorities (ordered)

1. **REAPER templates (sound first)**
   - funk.RPP is done (clean channel, piano to follow) – 3 classes remain:
     crunch (rock/blues/country/surf), electronic (synthwave/ambient),
     acoustic (ballad/country).
   - Rule: every template is a copy of metal.RPP ("Save as"), exactly .RPP.

2. **Arrangement / solo section (the "journey")**
   - A-B-A-C: verse -> chorus -> verse -> bridge with its own progression.
   - An explicit solo section that leaves room for the soloist (sparse).
   - Trivial to implement: one line in the arrangement YAML, no code.

3. **Bass intelligence**
   - Couple the bass rhythm to the kick (groove_analysis.kick_beats()
     already exists – DRY).
   - Walking passing tone on the "and of 4" (fifth or chromatic
     approach) – purely deterministic, testable.
   - Only AFTER the templates (otherwise you judge distortion instead of groove).

4. **Metadata + CLI (SEO bridge)**
   - Generate YouTube titles, descriptions with section timestamps and tags
     automatically from the manifest (almost free, high value).
   - CLI: "render genre X, key Y" instead of editing YAML by hand.
   - Seed sweep for mass production (goal: hundreds of different tracks
     per genre automatically) – same seed = reproducible, different
     seed = a different interpretation of the same song.
   - Only then: a seed registry (assigned (genre, mode, root, bpm, seed)
     combinations) – uniqueness by ID instead of audio comparison.

5. **Content ID check (process, not code)**
   - A one-off test upload (DistroKid/YouTube) before scaling.
   - Reminder: Content ID matches audio fingerprints, not compositions;
     the real risk is re-uploads of our tracks, not similarity.

## Open decision (not a design flaw, a design choice)

1. **Diatonic semitone rubs keys↔guitar (~20 genres).** The strictest
   reading of the conflict rule ("every keys pitch class must actually be
   played by the guitar in the track") triggers in ~20 genres – but because of
   DIATONIC semitones (scale tones a semitone apart within the same bar,
   e.g. C# against D), not because of chromatic non-scale tones. That is
   idiomatic (suspension/neighbour tone), not a design flaw like the
   chromatic G#/G in the blues.
   - The chromatic case is fixed (chord_qualities + snap, blues strictly
     tested, 0 rubs).
   - Only someone who wants the diatonic rubs gone entirely has to lock the
     guitar to chord tones in ALL genres (chord lock, as in the blues) – that
     removes the melodic/riff character. A listening test decides, not a test.

Done from the same audit:

- **Keys offset bug**: keys are now timed events per section
  (`arrange.py`), written via `write_events` instead of `_write_single_track`
  (`midi_out.py`). In the 16 genres with a keys-less intro, the keys no longer
  play 4–8 bars too early. Regression test:
  `test_blues_shuffle_keys_start_after_intro`.

> **IMPORTANT – blast radius:** all earlier listening judgements based on the 16
> genres with a keys-less intro (e.g. `contour_bias` in stoner_doom, the
> `pitch_accent_coupling` dosages) were made on **shifted keys** and are
> therefore uncertain. `out_baseline/` (reference) has to be re-rendered after the
> offset fix. Only then may these values be reused or readjusted
> (listen first, then build).
- **Blues rubs (A7 too)**: `_snap_quality_bars` locks the guitar to chord tones
  in all `chord_qualities` bars (decision: strict rather than left
  idiomatic). Per-bar conflict test green:
  `test_blues_shuffle_no_semitone_rubs_per_bar`. Listening test still pending.
- **Keys voice leading (code rule)**: block voice leading (`voice_lead`)
  per bar + continuity across section boundaries (`start_prev`). No more
  jumping around the keyboard (blues max 22 -> 11 semitones), movement between
  consecutive chords: classic 3.9 / metal 4.0 / reggae 4.0 / funk 3.5–4.4 semitones
  (max <= 11). Regression tests: `test_keys_no_register_drift`,
  `test_snap_quality_bars_arithmetic`, `test_keys_patterns_never_produce_float_ticks`.

## Deliberately postponed

- n-grams (IDyOM short-term model) – only once form and sound hold up.
- Guitar slides (pitch bend) – after the templates.
- Keys rhythm (comp/stabs) and voicings (power/shell/open) – after the
  voice-leading listening test.
- **Keys accompaniment without rhythmic variety (side finding, rub test).** The
  default arpeggio puts every note at `ticks_per_beat - 20` (= 460 ticks):
  no hold, no short stab, everything the same length — the same picture as the
  guitar before held notes. Source: `src/harmony.py:132`, made visible
  by `tests/test_keys_conflict.py` (the 9×460 were this constant, not a
  rub). Solved by **breaks phase 2** (shot/hold, `docs/BREAKS_SPEC.md`).
- Video generation – a separate post-production microservice based on the
  finished WAVs + metadata, never in the core engine.

## Non-goals

- No swing/jazz, no odd time signatures, no neo-soul chords.
- No "surprise" in the accompaniment: predictability is the function
  of a backing track (MELODY_RESEARCH.md, chapter 4).

## Rollback points

- v0.4.0 (before drum fills), v0.5.0 (before voice leading)
- out_baseline/ = reference state of the 27 mastered tracks
