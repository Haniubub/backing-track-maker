"""Voice Leading: minimal movement between chords.

Pure functions without rng. The rule is universal (the shortest path
between two chords is always the shortest path); the genre only sets
the voicing type (triad, later power/shell/open).
"""
import itertools


def _octave_placements(pc, low, high):
    """All octave positions of a pitch class within [low, high]."""
    n = pc % 12
    while n < low:
        n += 12
    placements = []
    while n <= high:
        placements.append(n)
        n += 12
    return placements


def _best_combination(placements, key, prefer_compact=True):
    """Picks the combination that minimizes key (tie: the more compact one)."""
    best_combo = None
    best_cost = None
    best_span = None
    for combo in itertools.product(*placements):
        cost = key(combo)
        span = max(combo) - min(combo)
        if (best_combo is None or cost < best_cost
                or (cost == best_cost and prefer_compact and span < best_span)):
            best_combo = combo
            best_cost = cost
            best_span = span
    return sorted(best_combo)


def _movement_cost(combo, prev_sorted):
    """Total movement of a candidate against the previous chord.

    Equal lengths: exactly the previous sum over the sorted pairs.
    Different lengths (triad <-> seventh chord): the common
    pairs are summed sorted, surplus notes of the longer
    list are measured against the middle of the shorter one (close position around the held sound).
    """
    a = sorted(combo)
    b = sorted(prev_sorted)
    if not b:
        raise ValueError("prev_pitches must not be empty")
    if len(a) == len(b):
        return sum(abs(x - y) for x, y in zip(a, b))
    if len(a) < len(b):
        a, b = b, a  # a is the longer list
    mid = sum(b) / len(b)
    cost = sum(abs(x - y) for x, y in zip(a[:len(b)], b))
    cost += sum(abs(x - mid) for x in a[len(b):])
    return cost


def voice_lead(prev_pitches, chord_pitch_classes, low, high):
    """Picks the inversion of the target chord with the least
    total movement relative to prev_pitches.

    prev_pitches: list of the most recently played MIDI notes, or None
                  for the first chord (then the middle register
                  is chosen).
    chord_pitch_classes: pitch classes of the target chord (0-11 or
                         absolute MIDI notes; mod 12 internally). Three- and
                         four-note chords (seventh chords such as dom7) are supported.
    Returns: ascending sorted list of MIDI notes in [low, high].
    """
    placements = [_octave_placements(pc, low, high) for pc in chord_pitch_classes]

    if prev_pitches is None:
        mid = (low + high) / 2.0
        return _best_combination(placements, lambda combo: sum(abs(c - mid) for c in combo))

    prev_sorted = sorted(prev_pitches)
    return _best_combination(
        placements,
        lambda combo: _movement_cost(combo, prev_sorted),
    )
