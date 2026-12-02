# Ending (ring-out) + tremolo – specification

Two separate parts: **Part A** (ending/ring-out – a product defect, first) and
**Part B** (tremolo). Both start in `metal_mid` only.

## Part A – Ending (ring-out)

### Problem (verified in code)
- `metal_mid` outro: 8 bars `[drums, bass]`, then the end. There are no
  ring-out bars; the last note/last crash cuts off abruptly.
- `templates/*.RPP`: `RENDER_TRIM 0.000001 0.000001 0 0` → **render tail = 0**,
  and there is no `RENDER_TAILMS` line. REAPER cuts exactly at `LENGTH`
  – the amp/reverb tail of the last note is lost. That is the hidden
  trap, NOT the MIDI note length.

### Four decisions

1. **Ring-out bars belong INSIDE the outro section, not after it.**
   Then `LENGTH`, the manifest and the song duration account for them
   automatically, and `render.py` stays untouched (as far as length goes).
   Appending AFTER the arrangement would be the path where something later
   stops adding up.
2. **REAPER render tail: NOT via `RENDER_TAILMS`.** The line is not called that –
   REAPER does not know `RENDER_TAILFLAG`/`RENDER_TAILMS` (project load warning,
   entries are ignored). The reliable way would be to set the "Tail" value in
   the render dialog and look up the RPP line it actually produces –
   but that is NOT needed: with `ring_out_bars` and the guitar in the outro,
   the ending is complete within the bar boundaries anyway (the hard
   project cut only hits the reverb tail, not the note).
3. **Tremolo per bar, not per beat.** A single tremolo beat between normal
   strokes is a stutter, not a tremolo – the same mistake as the scattered
   power chords (first night).
4. **`hold_pitch` belongs to the cell, not to the genre.** If every stroke in
   `riff.py` gets its own Markov step, the tremolo turns into a run.
   That is the check in B1 – it decides whether the rest works.

### Part A – implementation (current state, metal_mid)
- The outro plays with guitar (8 bars); the last `ring_out_bars` (3) bars are
  the ring-out: guitar power chord, bass root, keys tonic chord (one held
  note each), drums only a crash on the one. `_ring_out` clears the beat
  before it (no double hit). Within the bar boundaries – no render tail.
- The last bar before the ring-out gets a **fill** (tom roll), no
  double crash (grooves with `crash: [0]` suppress the accent crash).
- **Denser run-up to the end**: `outro_taper_bars` (8) with a **log curve**
  (keep ratio 0.75 → 0.15, velocity 0 dB → −4.4 dB, linear in dB), monotonically
  non-increasing. The alternative `outro_fill_bars` (double fill as emphasis)
  remains an option; the taper is not applied with it.

### Decision (after listening test)
- **The taper is the default for the rock/metal group.** The listening test
  contradicts the convention "rock ends emphatically": the sources talk about
  *songs*; a **backing track** is different – whoever plays over it wants
  **room to wind down**, not the band turning it up at the end. That is a
  product characteristic, not a defect.
- `outro_fill_bars` (emphasis) stays in the code for genres where it fits, or
  as an option.
- **Open (next pass):** does the taper also work for funk, reggae and
  ambient, or is a (pure) fade better there?

## Part B – Tremolo

- Tremolo = fast note repetition across a whole bar (not individual
  beats). Implemented through a cell with `hold_pitch` (same pitch across all
  tremolo strokes) so that no Markov run appears.

### B1 result (research, state verified)

**YES** – every stroke gets its own Markov step. In
`src/riff.py` `_generate_motif()` the inner loop
`for start, duration, stroke in cell_evs` draws
`chain_use.next(current_pitch, rng)` once per stroke; `current_pitch` is
updated after every stroke. Cell strokes: updown 4, triplet 3, gallop/revgallop 3,
downpm 2, sustain/skank 1, rest 0. Exceptions: `root_on_downbeat` (root,
no next) and cadence (its own chain).

Consequence: `hold_pitch` is necessary and not trivial – it has to draw the pitch
once per tremolo cell and freeze it across that cell's strokes, carry the
Markov state forward consistently (freeze vs. keep running invisibly),
behave in a defined way with `root_on_downbeat`/cadence, and apply before
`_apply_voicing`/`_apply_jitter`.
