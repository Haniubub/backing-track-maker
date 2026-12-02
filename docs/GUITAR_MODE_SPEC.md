# Specification: a second guitar mode — accompaniment instead of riff

## The finding

The guitar engine produces a **riff**: a line with occasional
power chords. Country, funk and reggae, however, need **accompaniment** — bass
and chord rhythmically separated, three to four notes at once.

Those are two different ways of playing, not two timbres. No
template and no parameter fixes that.

**Country is the first case, but not the only one.** Reggae needs the
offbeat stroke, funk the sixteenth accents. Hence a second mode,
not a country special case.

## Why it is possible now

| Building block | State |
|---|---|
| `voice_lead(prev, classes, low, high)` | pure function, not tied to the keys — provides the chord tones |
| `snare_beats` + `cells_on_snare` | beat distinction already exists |
| `generate_riff(..., genre, ...)` | the genre dict is passed through, branching is possible |

None of this has to be built from scratch.

---

## 1. The field

```yaml
guitar_mode: riff        # default — current behaviour, unchanged
```

Second value in this step: `boom_chick`.

Later, `offbeat` (reggae) and `stabs` (funk) join as further values.
Hence **one** field with several values, not `mode` plus `pattern` —
the second level is not needed.

## 2. What `boom_chick` means

The classic country rhythm: bass note on beats 1 and 3, full
chord stroke on 2 and 4. It imitates upright bass plus rhythm guitar.

Translated to beat indices 0 to 3:

| Beat | What is played |
|---|---|
| 0 | **Boom**: a single note, the root of the current chord |
| 1 | **Chick**: full chord, down- and upstroke (two eighths) |
| 2 | **Boom**: a single note, the **fifth** of the current chord |
| 3 | **Chick**: full chord, down- and upstroke |

Alternating between root and fifth is the core — it creates the
illusion of a bassist playing along and gives a static chord
movement.

## 3. The strum

A real stroke is not simultaneous: the pick rolls across the
strings. Without that offset it sounds like an organ, not a guitar.

```yaml
strum_spread_ticks: 12    # offset between the lowest and highest note
```

The notes of a chord therefore start one after another, evenly spread over
`strum_spread_ticks`. On the downstroke from low to high, on the
upstroke the other way round.

The chord tones come from `voice_lead` with the pitch classes of the
current chord. The range sits above the boom note:

```yaml
strum_range: [55, 76]     # where the chords sit
```

The boom note keeps using `root_range`.

## 4. The trap: `derive_bass`

`derive_bass` takes the **lowest** guitar pitch per start time and
doubles it an octave lower.

With `boom_chick` this would also apply to the chick strokes — the bass would
then play on all four beats instead of only on 1 and 3. That destroys
exactly the separation that makes the rhythm.

**Rule:** with `guitar_mode: boom_chick` the bass follows the boom notes only,
i.e. the events on even beat indices.

That is correct, by the way: in country the upright bass really does double
the guitar's alternating bass.

## 5. Explicitly out of scope

**Bass runs between chord changes** — the second signature technique: instead of
jumping from one chord to the next, the bass walks up or down in steps.
That is a separate step, once `boom_chick` holds up audibly.

**Palm muting** — the Johnny Cash variant, where the strings are muted
to produce a snare-like sound. That needs keyswitches
in the sample library, not rhythm logic.

**Power chords.** With `boom_chick`, `powerchord_prob` has no effect — the
chords come entirely from `voice_lead`, including the third.

---

## 6. Tests

- **`test_guitar_mode_riff_neutral`** — with `guitar_mode: riff` (or a
  missing field) the events are bit-identical to the current state.
- **`test_boom_chick_beat_structure`** — exactly one event on even beats,
  at least three on odd beats.
- **`test_boom_alternates_root_fifth`** — beat 0 carries the root of the
  current chord, beat 2 its fifth.
- **`test_chick_is_chord_tones`** — every pitch class of a chick stroke
  belongs to the current chord.
- **`test_strum_is_spread`** — the events of a chick stroke do not all
  start at the same time; the span equals `strum_spread_ticks`.
- **`test_bass_follows_boom_only`** — with `boom_chick` there is no
  bass event on an odd beat.

The second-to-last test is the one that decides the sound. Without the offset
it sounds like a keyboard instrument.

---

## 7. Order

1. Field, validation, neutral test. `guitar_mode: riff` everywhere — nothing
   changes, all tests stay green.
2. Implement `boom_chick`, set it **only in `country`**, render, listen.
3. If it holds up: tune `strum_spread_ticks` and `strum_range` by
   ear.
4. Only then consider whether `offbeat` and `stabs` come next.

Do not build several modes at once. With a bad result it would otherwise
be unclear whether the idea or the implementation is to blame.
