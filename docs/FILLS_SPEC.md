# Drum fills – specification

Goal: the drums should mark phrase and section transitions instead of
repeating one bar for minutes ("a metronome with a timbre").

## Current state (verified)

- `src/groove_builder.py` already has `fill_events(rng, tpb)`: a one-bar fill
  (backbeat on 0/2, 16th tom/snare roll on beat 3) – procedural, not from YAML.
- `src/midi_out.py` `_build_groove_events` replaces the **last bar of every
  section** with the fill, plus a crash accent every 4 bars
  (`crash_accent_event`).
- **Problem:** sections are 40–48 bars long → a fill only fires every ~40+
  bars (only at section transitions). There are NO periodic fills within
  phrases and no configurable fill groove. That is why it sounds like
  a metronome.

## Rule (code, universal)

1. A fill **replaces ONLY the last two beats** (beats 2-3) of a bar.
   The groove continues normally on beats 0-1 – the fill **builds up**, it
   takes nothing away. (Previously the whole bar was cleared: thinner than the
   groove = a hole, not a transition.)
2. The roll runs over **two beats**: eight sixteenths, velocity rising
   90 → 120 (toms/snare).
3. **No separate fill crash.** The crash still comes every 4 bars from
   `crash_accent_event` – otherwise two crashes overlap when `fill_every` and
   the 4-bar grid coincide.
4. `fill_every` counts **within the section** (restarted per section),
   so the fill does not land in the middle of a phrase when the
   section length (40/8/4) is not divisible by the period.

## Amount (genre YAML)

```yaml
fill_every: 8                 # every 8 bars: beats 2-3 of the 8th bar as a roll
fill_at_section_end: true     # additionally before every section change
```

- `fill_every` (optional, int ≥ 1): period length in bars, within the
  section. Without the field = no periodic fills (neutral).
- `fill_at_section_end` (optional, bool): last bar before every section
  change. Default = current behaviour (true), so genres without the field
  stay bit-identical.
- `fill_groove` (optional, POSTPONED): a fill groove from `grooves.yaml`
  would need tom support in `groove_builder` (which only has
  kick/snare/crash/hihat/ride). The procedural `fill_events` (tom roll) is
  the actual fill. `fill_groove` comes as a separate step when other
  fill types (e.g. syncopated fills without toms) are needed.

## Fill groove selection

- The fill groove is a **separate one-bar loop** in `grooves.yaml` (e.g.
  `own_metal_fill`: more toms, 16ths, crash at the end). It is the same thing
  as a normal groove – just with different content. `groove_builder` does not
  need to treat it specially.
- One matching fill per template class (crunch/electronic/acoustic) –
  matching the existing groove/template split.

## Neutral test (0 = bit-identical)

- Genres without the three fields produce **exactly** the current drums
  (procedural fill only at the section end, crash every 4 bars). Verified as a
  golden test against the current state.

## Validation (genres.py)

- `fill_groove` must be an existing groove name from `grooves.yaml`
  (unknown → ValueError, as with cells).
- `fill_every` int ≥ 1; `fill_at_section_end` bool.

## Tests

- Periodic fill: with `fill_every: 8`, bars 7, 15, 23 … are fills
  (tom/snare roll present, normal groove removed in the fill bar).
- Section-end fill: the last bar before a section change is a fill.
- `fill_groove`: the fill bar uses the notes of the configured groove.
- Neutral: without the fields → identical drums as before.
- A crash sits on every fill start.

## Second step (later, not implemented here)

The fill must not ignore the guitar: in the fill bar the guitar drops out
or plays an accent. That is a separate step AFTER the fills – otherwise
a drum transition against a riff that stubbornly keeps going sounds torn apart.
Proposed mechanism for later: the fill bar is reported to the guitar
(a flag per bar), which sets `cells_on_kick` to "rest" there or accents the
last stroke. Decision after the listening test of the fills.
