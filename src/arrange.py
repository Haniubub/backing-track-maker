import hashlib
import os
from dataclasses import dataclass
from typing import List

from . import theory
from . import harmony
from . import riff
from . import bass
from . import groove_analysis
from .model import NoteEvent
from .theory import clamp_to_range


@dataclass(frozen=True)
class Section:
    name: str
    bars: int
    instruments: List[str]
    groove: str
    progression: List[int]


VALID_INSTRUMENTS = ("drums", "bass", "keys", "guitar")


def load_arrangement(genre: dict, default_bars: int = 16) -> List[Section]:
    """Reads genre["arrangement"] (list of section dicts) with validation.

    Without an arrangement field, a single section spanning all bars
    with all instruments is created (backward compatibility).
    """
    raw = genre.get("arrangement")
    if raw is None:
        return [Section(name="main", bars=default_bars,
                        instruments=list(VALID_INSTRUMENTS),
                        groove=genre.get("groove", "own_metal_8.mid"),
                        progression=genre.get("progression", [0]))]

    if not isinstance(raw, list) or len(raw) == 0:
        raise ValueError("arrangement must be a non-empty list of sections")

    sections = []
    for sec in raw:
        name = sec.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError("arrangement section must have a 'name'")
        bars = sec.get("bars")
        if not isinstance(bars, int) or bars <= 0:
            raise ValueError(f"arrangement section '{name}': bars must be a positive integer")
        instruments = sec.get("instruments", list(VALID_INSTRUMENTS))
        if not isinstance(instruments, list) or len(instruments) == 0:
            raise ValueError(f"arrangement section '{name}': instruments must be a non-empty list")
        for inst in instruments:
            if inst not in VALID_INSTRUMENTS:
                raise ValueError(f"arrangement section '{name}': unknown instrument '{inst}'")
        groove = sec.get("groove", "own_metal_8.mid")
        if not isinstance(groove, str) or not groove:
            raise ValueError(f"arrangement section '{name}': groove must be a filename")
        progression = sec.get("progression", [0])
        if not isinstance(progression, list) or len(progression) == 0:
            raise ValueError(f"arrangement section '{name}': progression must be a non-empty list")
        if not all(isinstance(x, int) and 0 <= x <= 6 for x in progression):
            raise ValueError(f"arrangement section '{name}': progression must contain integers 0..6")
        sections.append(Section(name=name, bars=bars, instruments=instruments,
                                groove=groove, progression=progression))
    return sections


def derive_seed(base_seed, *labels):
    """Deterministic sub-seed derivation from base seed + labels.

    Backward compatible: the existing section algorithm
    (base_seed * 1000 + i * 77) stays unchanged so that tracks already rendered
    remain identically reproducible with the same seed. Only new
    components (labels != "section") use the low-collision sha256
    derivation.
    """
    if labels and labels[0] == "section":
        # existing algorithm, unchanged for reproducibility
        return base_seed * 1000 + labels[1] * 77
    h = hashlib.sha256(f"{base_seed}:{':'.join(map(str, labels))}".encode()).hexdigest()
    return int(h[:8], 16)


def _shift(events: List[NoteEvent], offset_ticks: int) -> List[NoteEvent]:
    return [NoteEvent(start=ev.start + offset_ticks, duration=ev.duration,
                      pitch=ev.pitch, velocity=ev.velocity)
            for ev in events]


def _ring_out(events: List[NoteEvent], start_ticks: int,
              held_pitches: List[int], duration_ticks: int,
              velocity: int = 100, gap_ticks: int = 480) -> List[NoteEvent]:
    """Ring-out: remove all events from the beat before the "one" onwards, otherwise hold.

    Every track gets a single held note (or chord) on the
    "one" of the first ring-out bar, over the full ring-out length. So that the
    final chord comes as ONE stroke, the last beat before it is also
    cleared – otherwise the last riff note (often the same power chord)
    blurs with the "one" into a double hit. No event starts after the "one".
    """
    kept = [ev for ev in events if ev.start < start_ticks - gap_ticks]
    for p in held_pitches:
        kept.append(NoteEvent(start=start_ticks, duration=duration_ticks,
                              pitch=p, velocity=velocity))
    return kept


def _taper_guitar(events, taper_start, taper_bars, ticks_per_beat):
    """Thins the riff out GRADUALLY in the taper bars (denser run-up to the end).

    Professional standard: start the fade early enough (outro_taper_bars, not too short)
    and lower the levels LOGARITHMICALLY (human loudness perception),
    not linearly. Accented beats (beat 0 and 2) stay the longest; which
    others drop out is decided deterministically by an rng. Velocity log down to 0.6.
    """
    import random as _random
    import math

    by_bar = {b: [] for b in range(taper_start, taper_start + taper_bars)}
    for ev in events:
        bar = ev.start // (4 * ticks_per_beat)
        if bar in by_bar:
            by_bar[bar].append(ev)
    bars_sorted = sorted(by_bar)
    n = len(bars_sorted)
    rng = _random.Random(taper_start * 7919 + len(events))

    # keep ratio per bar: log curve 0.75 -> 0.15 (perceptually even),
    # strictly monotonically decreasing.
    def keep_frac(i):
        if n <= 1:
            return 0.15
        return 0.75 * (0.15 / 0.75) ** (i / (n - 1))

    keeps = []
    prev = None
    for i, bar in enumerate(bars_sorted):
        keep = max(1, round(keep_frac(i) * len(by_bar[bar])))
        if prev is not None:
            keep = min(keep, max(1, prev - 1))  # guaranteed decrease
        keeps.append(max(1, keep))
        prev = keeps[-1]

    def beat(ev, bar):
        return (ev.start - bar * 4 * ticks_per_beat) / ticks_per_beat

    # Events to keep per bar: accents (beat 0/2) first, root before fifth,
    # the rest deterministically via rng.
    keep_start = {}
    for i, bar in enumerate(bars_sorted):
        evs = by_bar[bar]
        ordered = []
        for ev in evs:
            bt = beat(ev, bar)
            accented = 0 if (abs(bt) < 0.01 or abs(bt - 2.0) < 0.01) else 1
            # Root (lowest pitch at the start) is preferred -> fewer power chords
            same_start = [e.pitch for e in evs if e.start == ev.start]
            fifth = 1 if (len(same_start) > 1 and ev.pitch == max(same_start)) else 0
            ordered.append((accented, fifth, rng.random(), ev))
        ordered.sort(key=lambda x: (x[0], x[1], x[2]))
        keep_start[bar] = set(id(e) for _, _, _, e in ordered[:keeps[i]])

    out = []
    for ev in events:
        bar = ev.start // (4 * ticks_per_beat)
        if bar not in by_bar:
            out.append(ev)
            continue
        if id(ev) not in keep_start[bar]:
            continue  # thinned out
        i = bars_sorted.index(bar)
        # Velocity-Log-Kurve: 0 dB -> -4.4 dB (0.6), linear in dB
        db = -4.4 * i / max(1, n - 1) if n > 1 else -4.4
        factor = 10 ** (db / 20.0)
        out.append(NoteEvent(start=ev.start, duration=ev.duration, pitch=ev.pitch,
                             velocity=max(1, int(round(ev.velocity * factor)))))
    return out


def cap_bars_by_time(bars: int, bpm: float, cap_seconds: float) -> int:
    """Caps a number of bars at a time limit.

    Duration = bars * 4 beats * 60 / bpm. If the duration exceeds cap_seconds,
    the number of bars is reduced. Deterministic pure function.
    """
    if bars <= 0:
        return 0
    bar_seconds = 4 * 60 / bpm
    within = int(cap_seconds / bar_seconds)
    return max(1, min(bars, within))


def build_track(genre: dict, mode: str, root: str, seed: int,
                groove_dir: str, ticks_per_beat: int = 480,
                bpm: float = 120) -> dict:
    """Builds all tracks across the song structure.

    Returns: {
        "sections": [Section],         # groove segments for midi_out
        "groove_segments": [(path, bars), ...],
        "gtr_l": [NoteEvent], "gtr_r": [NoteEvent],
        "bass": [NoteEvent], "keys": [NoteEvent],
        "total_bars": int,
    }
    """
    sections = load_arrangement(genre)
    scale = theory.MODES[mode]
    root_midi = theory.note_name_to_midi(root)
    bass_low, bass_high = genre["bass_range"]

    gtr_l, gtr_r, bass_notes = [], [], []
    keys_notes = []
    keys_prev = None  # last keys position -> carries voice leading across sections
    groove_segments = []

    bar_offset = 0
    for i, sec in enumerate(sections):
        sec_seed = derive_seed(seed, "section", i)
        groove_name = sec.groove if sec.groove.endswith(".mid") else sec.groove + ".mid"
        groove_path = os.path.join(groove_dir, groove_name)
        offset_ticks = bar_offset * 4 * ticks_per_beat

        # Drums: segment for this section's groove
        groove_segments.append((groove_path, sec.bars))

        if "guitar" in sec.instruments:
            kicks = groove_analysis.kick_beats(groove_path, sec.bars, ticks_per_beat)
            snares = groove_analysis.snare_beats(groove_path, sec.bars, ticks_per_beat)
            sec_genre = dict(genre)
            sec_genre["progression"] = sec.progression
            g_l = riff.generate_riff(mode, root, sec.bars, sec_genre, kicks,
                                     "guitar", seed=sec_seed,
                                     snare_beats=snares, ticks_per_beat=ticks_per_beat)
            g_r = riff.generate_riff(mode, root, sec.bars, sec_genre, kicks,
                                     "guitar", seed=sec_seed,
                                     snare_beats=snares, ticks_per_beat=ticks_per_beat)
            gtr_l += _shift(g_l, offset_ticks)
            gtr_r += _shift(g_r, offset_ticks)
            if "bass" in sec.instruments:
                bass_notes += _shift(
                    bass.derive_bass(g_l, bass_low, bass_high,
                                     follow=genre["bass_follow"],
                                     velocity_scale=genre["bass_velocity_scale"],
                                     ticks_per_beat=ticks_per_beat),
                    offset_ticks)

        if "bass" in sec.instruments and "guitar" not in sec.instruments:
            # Bass without guitar: root of the harmony as quarter notes.
            # (The ring-out at the end is set later as a uniform ring-out
            #  for all tracks, see below.)
            for bar in range(sec.bars):
                degree = harmony.progression_degree(sec.progression, bar)
                tones = harmony.chord_tones(
                    scale, degree, root_midi,
                    genre.get("chord_qualities", {}))
                bass_pitch = clamp_to_range([tones[0]], bass_low, bass_high)[0]
                bar_start = (bar_offset + bar) * 4 * ticks_per_beat
                for beat in range(4):
                    bass_notes.append(NoteEvent(
                        start=bar_start + beat * ticks_per_beat,
                        duration=ticks_per_beat,
                        pitch=bass_pitch,
                        velocity=90,
                    ))

        if "keys" in sec.instruments:
            # Keys as timed events: the chord is placed per bar according to
            # keys_pattern (default: quarter-note arpeggio). The starts
            # are relative to the section start and are shifted here,
            # so that the keys play ONLY in their sections (e.g. never during
            # an intro without keys) and stay in sync with guitar/bass –
            # previously they always started at bar 0.
            sec_keys, sec_keys_prev = harmony.keys_notes(
                scale, root_midi, sec.bars, sec.progression,
                theory.RANGES["keys"],
                voicing=genre.get("keys_voicing", "triad"),
                chord_qualities=genre.get("chord_qualities", {}),
                keys_pattern=genre.get("keys_pattern"),
                keys_patterns=genre.get("keys_patterns"),
                ticks_per_beat=ticks_per_beat,
                seed=sec_seed,
                start_prev=keys_prev)
            keys_notes += _shift(sec_keys, bar_offset * 4 * ticks_per_beat)
            keys_prev = sec_keys_prev

        bar_offset += sec.bars

    # Harmonic functions per section (T/S/D/M) – metadata for
    # later tension/cadence logic, already documented in the track.
    harmonic_functions = [
        [harmony.chord_function(scale, d) for d in sec.progression]
        for sec in sections
    ]

    # Drum fill configuration (periodic + section end + ending fill), from the genre.
    fill = {
        "every": genre.get("fill_every"),
        "at_section_end": genre.get("fill_at_section_end", True),
        "outro_fill_bars": genre.get("outro_fill_bars", 1),
    }

    # Ending/ring-out: in the last ring_out_bars bars EVERY track plays
    # a single held note over the full length – guitar a
    # power chord, bass the root, keys the tonic chord. (Drums: only a
    # crash on the one, handled in midi_out.) No event starts after
    # the "one" of the first ring-out bar.
    # Time limits for the ending: taper <= 12 s, ring-out <= 6 s
    # (computed from the BPM) - fast genres keep 8, doom @55 gets shortened.
    ring_out_bars = cap_bars_by_time(genre.get("ring_out_bars", 0), bpm, 6.0)
    ring_out = None
    if ring_out_bars > 0:
        start_ticks = (bar_offset - ring_out_bars) * 4 * ticks_per_beat
        duration = ring_out_bars * 4 * ticks_per_beat
        root = clamp_to_range([root_midi], bass_low, bass_high)[0]
        # Guitar: power chord (root + fifth), placed in the guitar range
        gtr_low, gtr_high = genre["root_range"]
        gtr_root = clamp_to_range([root_midi], gtr_low, gtr_high)[0]
        gtr_fifth = gtr_root + 7
        # Keys: tonic chord (root, third, fifth), middle register
        tonic = harmony.chord_tones(scale, 0, root_midi)
        k_low, k_high = theory.RANGES["keys"]
        keys_chord = sorted(clamp_to_range(list(tonic), k_low, k_high))
        # Bass: root (placed in the bass range)
        bass_root = clamp_to_range([root_midi], bass_low, bass_high)[0]

        gtr_l = _ring_out(gtr_l, start_ticks, [gtr_root, gtr_fifth], duration,
                          gap_ticks=ticks_per_beat)
        gtr_r = _ring_out(gtr_r, start_ticks, [gtr_root, gtr_fifth], duration,
                          gap_ticks=ticks_per_beat)
        bass_notes = _ring_out(bass_notes, start_ticks, [bass_root], duration,
                               gap_ticks=ticks_per_beat)
        keys_notes = _ring_out(keys_notes, start_ticks, keys_chord, duration,
                               gap_ticks=ticks_per_beat)
        ring_out = {"start_ticks": start_ticks, "bars": ring_out_bars}

    # Denser run-up to the end: in the last outro_taper_bars bars BEFORE the
    # ring-out the riff is thinned out (more space, quieter, fewer power chords).
    taper_bars = cap_bars_by_time(genre.get("outro_taper_bars", 0), bpm, 12.0)
    # With outro_fill_bars > 1 (emphatic ending) no taper is applied.
    if taper_bars > 0 and ring_out and genre.get("outro_fill_bars", 1) <= 1:
        taper_start = bar_offset - ring_out["bars"] - taper_bars
        gtr_l = _taper_guitar(gtr_l, taper_start, taper_bars, ticks_per_beat)
        gtr_r = _taper_guitar(gtr_r, taper_start, taper_bars, ticks_per_beat)

    return {
        "sections": sections,
        "groove_segments": groove_segments,
        "gtr_l": gtr_l,
        "gtr_r": gtr_r,
        "bass": bass_notes,
        "keys": keys_notes,
        "total_bars": bar_offset,
        "harmonic_functions": harmonic_functions,
        "fill": fill,
        "ring_out": ring_out,
        "taper": {"bars": taper_bars},
    }
