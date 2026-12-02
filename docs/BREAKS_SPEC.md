# Specification: note length + breaks (rest / shot / hold / push)

> Replaces HOLD_NOTES_SPEC.md. Two PHASES, built and tested separately:
> Phase 1 = explicit note length (the foundation, tested on its own), Phase 2 =
> operators (rest/shot/hold/push). Not all four at once.

## Context (BiaB = concepts, MMA = mechanics)

Band-in-a-Box has solved the same problem commercially for 35 years: patterns
up to 8 beats, weighted, random; breaks (rest/shot/hold) as bar events
across instruments; push (anticipated chord change).

MMA (GPL, Python, text format) provides the **mechanics**: pattern =
`beat length velocity` — the **length belongs to the note, not to the pattern**.
That removes the one-beat limit without giving cells a special role.
In addition there is `Shift` (push) and `DefGroove ...End` (the ending as its
own groove — which confirms the metal ending result).

**Correction:** held notes are bar/chord events across instruments
(BiaB), not cell events per instrument (that was the mistake of the
held-notes spec).

---

## Phase 1 — Explicit note length (foundation)

**Problem:** cells are one beat long. doom/stoner_doom/ambient/ballad
need chords that ring for 4–8 seconds (a whole bar at 55 BPM).

**Solution:** every stroke gets a **length in beats** (MMA model).
A note can ring for 2 or 4 beats. No one-beat limit, no
special role for the cell — `note_len_ratio` only scales strokes without
an explicit length (default 1 beat).

```python
CELLS = {
    "downpm":  [(0.0, "down", 0.5), (0.5, "down", 0.5)],   # eighths, length 0.5
    "sustain": [(0.0, "down", 1.0)],                       # full beat
    "hold2":   [(0.0, "down", 2.0)],                       # NEW: 2 beats
    "hold4":   [(0.0, "down", 4.0)],                       # NEW: 4 beats (bar)
}
```

- **Bar boundary:** a note must not reach into the next bar
  (motif repetition; otherwise collisions when copying). `hold4` = 1 bar, only
  selectable on beat 0; `hold2` on 0 or 2. (A filter line in cell selection.)
- **`_resolve_overlaps`** stays; thanks to the bar boundary, real
  overlaps are only jitter-sized. Test: `hold4` keeps ≥ 95 % of its length.
- **Test: `test_doom_median_duration`** — median note duration in doom
  > 2 beats. The outcome test (measures the question, not the mechanism).

**Phase 1 order:** `length` attribute + variable step size +
bar-boundary filter. **Do not change any genre file** (all tests green, nothing
sounds different). Then `hold2`/`hold4` only in `doom`, render, listen.

## Phase 2 — Operators (at bar level, across instruments)

Built on top of note length; **after** phase 1, tested separately.

| Operator | What | Origin |
|---|---|---|
| **Rest** | Instrument(s) drop out —— breathing room in the arrangement | BiaB |
| **Shot** | Chord once, then silence (duration ~60 ticks/beat, estimated) | BiaB |
| **Hold** | Hold a chord over N bars, coordinated across instruments (`except: [drums]`) | BiaB |
| **Push** | Anticipate the chord change (`Shift .5` — a directed timing offset) | MMA/BiaB |

**Mechanics:** in MMA, rest is `*`, a muted track is `-`, hold = long length,
push = `Shift`. At bar level as a `breaks` entry (probabilistic), with an
instrument list and a duration in bars. `DefGroove ...End` confirms: the
**ending is its own groove** (no special handling in code) — the source
for the 9 ending genres (`outro_style: fade`).

---

## Tests

**Phase 1** (outcome rather than mechanism):
- `test_note_length_neutral` — without long lengths bit-identical (23+ genres untouched).
- `test_hold4_spans_full_bar` — a `hold4` note = 4 beats.
- `test_hold_never_crosses_bar` — no event crosses the bar boundary.
- `test_hold4_only_on_downbeat` — `hold4` only on beat 0, `hold2` on 0/2.
- `test_hold_survives_resolve_overlaps` — ≥ 95 % length after `_resolve_overlaps`.
- `test_doom_median_duration` — doom median > 2 beats. **The decisive one.**

**Phase 2:**
- `test_rest_removes_instruments`, `test_shot_then_silence`,
  `test_hold_coordinated_across_instruments`, `test_push_anticipates_change`.
  All effect, not mechanism.

## Order

1. **Phase 1 (note length)** on its own — field, validation, bar boundary, neutral.
   `doom`, listen.
2. **Phase 2 (operators)** — rest, shot, hold, push one after another.
3. Then: A/B variants, ending grooves (`DefGroove ...End` principle),
   deepen the BiaB/MMA watch list.

## Out of scope

- **Manually typed chords** — everything is generated/weighted; `breaks` values
  are dosage in the YAML.
- **Notes across the motif boundary** (phase 1) — the long holds come as a
  hold break (phase 2).
- **Instrument-internal timbre** — a matter for the sample library, not MIDI.
