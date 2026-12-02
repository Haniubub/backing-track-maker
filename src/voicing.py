"""Voice Leading: minimal movement between chords.

Reine Funktionen ohne rng. Die Regel ist universell (der kürzeste Weg
zwischen zwei Akkorden ist immer der kürzeste Weg); das Genre dosiert nur
die Voicing-Art (triad, später power/shell/open).
"""
import itertools


def _octave_placements(pc, low, high):
    """Alle Oktavlagen einer Tonhöhenklasse innerhalb [low, high]."""
    n = pc % 12
    while n < low:
        n += 12
    placements = []
    while n <= high:
        placements.append(n)
        n += 12
    return placements


def _best_combination(placements, key, prefer_compact=True):
    """Wählt die Kombination, die key minimiert (Gleichstand: kompakter)."""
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
    """Gesamtbewegung eines Kandidaten gegen den vorherigen Akkord.

    Gleiche Längen: exakt die bisherige Summe über die sortierten Paare.
    Unterschiedliche Längen (Dreiklang <-> Vierklang): die gemeinsamen
    Paare werden sortiert verrechnet, überzählige Noten der längeren
    Liste gegen die Mitte der kürzeren (enge Lage um den liegenden Klang).
    """
    a = sorted(combo)
    b = sorted(prev_sorted)
    if not b:
        raise ValueError("prev_pitches must not be empty")
    if len(a) == len(b):
        return sum(abs(x - y) for x, y in zip(a, b))
    if len(a) < len(b):
        a, b = b, a  # a ist die längere Liste
    mid = sum(b) / len(b)
    cost = sum(abs(x - y) for x, y in zip(a[:len(b)], b))
    cost += sum(abs(x - mid) for x in a[len(b):])
    return cost


def voice_lead(prev_pitches, chord_pitch_classes, low, high):
    """Wählt die Umkehrung des Zielakkords mit der geringsten
    Gesamtbewegung gegenüber prev_pitches.

    prev_pitches: Liste der zuletzt gespielten MIDI-Noten, oder None
                  für den ersten Akkord (dann wird die mittlere Lage
                  gewählt).
    chord_pitch_classes: Tonhöhenklassen des Zielakkords (0-11 oder
                         absolute MIDI-Noten; intern mod 12). Drei und
                         vier Töne (Vierklänge wie dom7) werden unterstützt.
    Rückgabe: aufsteigend sortierte Liste von MIDI-Noten in [low, high].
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
