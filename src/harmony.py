from typing import List

from .theory import clamp_to_range


def progression_degree(progression: List[int], bar: int) -> int:
    """Degree of the chord progression for bar `bar` (cycling through the list)."""
    return progression[bar % len(progression)]


# Chord qualities: semitone offsets from the chord root.
# In the genre YAML they are assigned per SCALE DEGREE (0..6),
# not per absolute note – so the same mapping applies in every
# mode and every key (degree 4 = V chord, whether Mixolydian
# or Dorian; only the concrete notes come from the mode).
CHORD_QUALITIES = {
    "dom7": [0, 4, 7, 10],  # dominant seventh (root, major third, fifth, minor seventh)
}


def chord_function(scale: List[int], degree: int) -> str:
    """Harmonic function of a degree (functional harmony).

    - 'T' tonic (degree 0)
    - 'S' subdominant (degree 3 = 4th step)
    - 'D' dominant (degree 4 = 5th step)
    - 'M' mediant/secondary degree (all others)

    Basis for cadence hierarchies and tension arcs (T = rest,
    D = tension, S = mediating).
    """
    d = degree % len(scale)
    if d == 0:
        return "T"
    if d == 4:
        return "D"
    if d == 3:
        return "S"
    return "M"


def chord_tones(scale: List[int], degree: int, root_midi: int,
                qualities: dict = None) -> List[int]:
    """Chord tones for the degree, taken from the scale.

    Default: diatonic triad by stacking thirds
    (modal chords): degree d = notes on steps d, d+2, d+4.

    qualities: mapping scale degree (0..6) -> quality name from
    CHORD_QUALITIES (e.g. {4: "dom7"}). The quality is built relative
    to the degree's root (degree-based, not absolute), so
    the same mapping applies in every mode and every key.
    Everything not listed stays a diatonic triad.
    """
    if qualities is None:
        qualities = {}
    if degree in qualities:
        name = qualities[degree]
        if name not in CHORD_QUALITIES:
            raise ValueError(f"Unknown chord quality '{name}'")
        root = root_midi + scale[degree]
        return [root + off for off in CHORD_QUALITIES[name]]
    n = len(scale)
    return [root_midi + scale[(degree + k) % n] for k in (0, 2, 4)]


def keys_notes(scale: List[int], root_midi: int, bars: int,
               progression: List[int], instrument_range,
               voicing: str = "triad",
               chord_qualities: dict = None,
               keys_pattern: list = None,
               keys_patterns: list = None,
               ticks_per_beat: int = 480,
               seed: int = None,
               start_prev: list = None):
    """Builds the keys accompaniment as a list of NoteEvent (relative starts).

    Per bar the chord is voice-led (block voice leading, voice_lead:
    minimal total movement of the position relative to the previous chord; first chord
    in the middle register). On top sits the rhythmic figure – by default the
    quarter-note arpeggio (1-3-5-3 triad, 1-3-5-7 seventh chord), or via
    keys_pattern/keys_patterns a stab/comping figure. Block voice
    leading keeps the position stable (no jumping around the keyboard) and on a
    chord change moves only the voices that must move – a musical fact in code,
    not a dosage.

    voicing: "triad" = block voice leading (voice_lead); "raw" = root
              position without voice leading (A/B comparison).
    chord_qualities: degree-based chord qualities (see chord_tones).

    keys_pattern (optional): fixed figure per bar – list of {beat, dur, tone}:
        beat: beat position (0.0-4.0, e.g. 1.5 for an offbeat)
        dur:  duration in beats (short = stab, long = held)
        tone: position within the fingered voicing (0 = lowest note).
    keys_patterns (optional): POOL of figures; the seed picks one per bar –
      the keys vary with the track seed AND within the song (real comping).
    """
    from .model import NoteEvent
    from .voicing import voice_lead
    import random
    if voicing not in ("triad", "raw"):
        raise ValueError(
            f"keys_voicing '{voicing}' not implemented (only 'triad', 'raw')")
    low, high = instrument_range

    rng = random.Random(seed) if (keys_patterns is not None and seed is not None) else None

    events = []
    # previous position (block voice leading); start_prev connects sections
    prev = start_prev
    for bar in range(bars):
        degree = progression_degree(progression, bar)
        pcs = chord_tones(scale, degree, root_midi, chord_qualities)
        if voicing == "raw":
            chord = clamp_to_range(list(pcs), low, high)
        else:
            chord = voice_lead(prev, pcs, low, high)
            prev = chord

        if keys_patterns is not None:
            figure = keys_patterns[rng.randrange(len(keys_patterns))] if rng else keys_patterns[0]
        elif keys_pattern is not None:
            figure = keys_pattern
        else:
            figure = None

        if figure is None:
            seq = [0, 1, 2, 3] if len(chord) == 4 else [0, 1, 2, 1]
            for beat, role in enumerate(seq):
                events.append(NoteEvent(
                    start=(bar * 4 + beat) * ticks_per_beat,
                    duration=ticks_per_beat - 20,
                    pitch=chord[role % len(chord)],
                    velocity=100))
        else:
            # Stabs: tone = position within the voice-led voicing (0 = lowest).
            # Start = (bar*4 + beat) in ticks.
            for p in figure:
                events.append(NoteEvent(
                    start=int(round((bar * 4 + p["beat"]) * ticks_per_beat)),
                    duration=int(round(p["dur"] * ticks_per_beat)),
                    pitch=chord[p["tone"] % len(chord)],
                    velocity=p.get("velocity", 100)))
    return events, prev
