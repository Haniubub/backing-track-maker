import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.harmony import progression_degree, chord_tones, keys_notes, chord_function
from src.markov import MarkovChain
from src.theory import note_name_to_midi, MODES


def test_chord_tones_phrygian_tonic():
    # A4 phrygisch dominant, Grad 0: A, C#, E
    scale = MODES["phrygian_dominant"]
    root = note_name_to_midi("A")
    tones = chord_tones(scale, 0, root)
    assert tones == [69, 73, 76]


def test_chord_tones_phrygian_bII():
    # A4 phrygisch dominant, Grad 1 (bII): Bb, D, F
    scale = MODES["phrygian_dominant"]
    root = note_name_to_midi("A")
    tones = chord_tones(scale, 1, root)
    assert tones == [70, 74, 77]


def test_progression_cyclic():
    assert progression_degree([0, 1, 0, 1], 0) == 0
    assert progression_degree([0, 1, 0, 1], 1) == 1
    assert progression_degree([0, 1, 0, 1], 4) == 0  # zyklisch
    assert progression_degree([0], 42) == 0


def test_keys_notes_follow_progression():
    scale = MODES["phrygian_dominant"]
    root = note_name_to_midi("A")  # 69
    rng_range = (36, 96)
    notes, _ = keys_notes(scale, root, 2, [0, 1], rng_range)
    # Block-Voice-Leading, von Hand gerechnet:
    # Takt 0 (A,C#,E) erste Lage mittig -> [61, 64, 69], Brechung 1-3-5-3
    # Takt 1 (Bb,D,F) minimale Bewegung (+1 je Ton) -> [62, 65, 70]
    assert [ev.pitch for ev in notes] == [61, 64, 69, 64, 62, 65, 70, 65]
    assert [ev.start for ev in notes] == [0, 480, 960, 1440, 1920, 2400, 2880, 3360]
    assert all(ev.duration == 460 for ev in notes)
    assert all(ev.velocity == 100 for ev in notes)
    diffs = [abs(notes[i+1].pitch - notes[i].pitch) for i in range(len(notes)-1)]
    assert max(diffs) <= 7, f"Stimmführung zu groß: {diffs}"


def test_chord_function_tonic_subdominant_dominant():
    major = [0, 2, 4, 5, 7, 9, 11]
    assert chord_function(major, 0) == "T"
    assert chord_function(major, 3) == "S"
    assert chord_function(major, 4) == "D"
    assert chord_function(major, 1) == "M"  # Mediante
    # auch in Moll (äolisch) gilt die Stufen-Logik
    minor = [0, 2, 3, 5, 7, 8, 10]
    assert chord_function(minor, 0) == "T"
    assert chord_function(minor, 4) == "D"
    assert chord_function(minor, 3) == "S"


def test_chord_tones_dom7_degree():
    # A mixolydisch, Grad 4 (V): E7 = E, G#, B, D
    scale = MODES["mixolydian"]
    root = note_name_to_midi("A")  # 69
    tones = chord_tones(scale, 4, root, qualities={4: "dom7"})
    assert tones == [76, 80, 83, 86]


def test_chord_qualities_degree_based_across_modes():
    # Stufe 4 ist in Mixolydisch UND Dorisch die V-Stufe auf E:
    # dieselbe Dominantsept-Qualität, unabhängig vom Modus –
    # die Zuordnung ist stufenbasiert, nicht absolut.
    root = note_name_to_midi("A")
    for mode in ("mixolydian", "dorian"):
        tones = chord_tones(MODES[mode], 4, root, qualities={4: "dom7"})
        assert tones == [76, 80, 83, 86]


def test_chord_tones_default_unchanged_without_qualities():
    # Neutral: ohne qualities exakt das bisherige Verhalten
    scale = MODES["phrygian_dominant"]
    root = note_name_to_midi("A")
    assert chord_tones(scale, 0, root) == [69, 73, 76]
    assert chord_tones(scale, 0, root, qualities={}) == [69, 73, 76]


def test_chord_tones_unknown_quality_raises():
    import pytest
    scale = MODES["mixolydian"]
    root = note_name_to_midi("A")
    with pytest.raises(ValueError):
        chord_tones(scale, 4, root, qualities={4: "maj13"})


def test_keys_notes_dom7_four_quarter_pattern():
    # E7 in mittlerer Lage [62, 64, 68, 71] (D,E,G#,B), Brechung 1-3-5-7.
    scale = MODES["mixolydian"]
    root = note_name_to_midi("A")
    notes, _ = keys_notes(scale, root, 1, [4], (36, 96),
                          chord_qualities={4: "dom7"})
    assert [ev.pitch for ev in notes] == [62, 64, 68, 71]
    assert [ev.start for ev in notes] == [0, 480, 960, 1440]
    diffs = [abs(notes[i+1].pitch - notes[i].pitch) for i in range(len(notes)-1)]
    assert max(diffs) <= 9, f"Stimmführung zu groß: {diffs}"


def test_keys_notes_mixed_triad_to_dom7_voice_leads():
    # Takt 0: A-Dur-Dreiklang, Takt 1: E7 – Voice Leading zwischen
    # drei und vier Tönen: gemeinsame Töne liegen, die Septime rückt nach.
    scale = MODES["mixolydian"]
    root = note_name_to_midi("A")
    notes, _ = keys_notes(scale, root, 2, [0, 4], (36, 96),
                          chord_qualities={4: "dom7"})
    # Dreiklang A,C#,E -> Vierklang E7: minimale Block-Bewegung.
    assert [ev.pitch for ev in notes] == [61, 64, 69, 64, 62, 64, 68, 71]
    diffs = [abs(notes[i+1].pitch - notes[i].pitch) for i in range(len(notes)-1)]
    assert max(diffs) <= 9, f"Stimmführung zu groß: {diffs}"


def test_keys_patterns_seeded_variation():
    # Pool von Figuren: verschiedene Seeds -> unterschiedliche Keys-Sequenz,
    # gleicher Seed -> identisch (reproduzierbar).
    scale = MODES["dorian"]
    root = note_name_to_midi("A")
    patterns = [
        [{"beat": 0.0, "dur": 0.5, "tone": 0}],   # Grundton auf 1
        [{"beat": 1.5, "dur": 0.5, "tone": 1}],   # Terz auf "2 und"
    ]
    a, _ = keys_notes(scale, root, 8, [0], (36, 96), keys_patterns=patterns, seed=7)
    b, _ = keys_notes(scale, root, 8, [0], (36, 96), keys_patterns=patterns, seed=8)
    a2, _ = keys_notes(scale, root, 8, [0], (36, 96), keys_patterns=patterns, seed=7)
    assert [ev.pitch for ev in a] != [ev.pitch for ev in b], "Seeds variieren nicht"
    assert [ev.pitch for ev in a] == [ev.pitch for ev in a2], "nicht reproduzierbar"


def test_keys_pattern_stabs():
    # Funk-artiger Stab: nur auf "2 und" (1.5), kurz (0.5 Schlag), Terz (tone 1)
    scale = MODES["dorian"]
    root = note_name_to_midi("A")  # 69
    pattern = [{"beat": 1.5, "dur": 0.5, "tone": 1}]
    notes, _ = keys_notes(scale, root, 2, [0], (36, 96), keys_pattern=pattern)
    assert len(notes) == 2
    # Takt 0: (0*4 + 1.5)*480 = 720; Takt 1: (1*4 + 1.5)*480 = 2640
    assert [ev.start for ev in notes] == [720, 2640]
    # mido verlangt ganzzahlige Ticks – fraktionale Beats duerfen keinen Float erzeugen
    assert all(isinstance(ev.start, int) for ev in notes)
    assert all(ev.duration == 240 for ev in notes)
    # tone 1 = mittlere Stimme der stimmgefuehrten Lage (A-moll-Lage [64,69,72] -> 69)
    assert [ev.pitch for ev in notes] == [69, 69]


def test_keys_no_register_drift():
    # Block-Voice-Leading darf ueber viele Takte nicht zum Tastaturrand
    # ratschen (Drift-Fehler, der frueher Blues bis 93 / Funk bis 43 schob).
    scale = MODES["mixolydian"]
    root = note_name_to_midi("A")
    # Dreiklang-Progression: kompakte Spannweite
    n, _ = keys_notes(scale, root, 60, [0, 3, 0, 4], (36, 96))
    ps = [ev.pitch for ev in n]
    assert max(ps) - min(ps) <= 24, f"Register-Drift: {min(ps)}..{max(ps)}"
    # dom7 (chromatisch): nicht am Tastaturrand haengen, max Sprung <= 12
    n2, _ = keys_notes(scale, root, 60, [0, 0, 3, 0, 4, 3, 0, 4], (36, 96),
                       chord_qualities={3: "dom7", 4: "dom7"})
    ps2 = [ev.pitch for ev in n2]
    assert 48 <= min(ps2) and max(ps2) <= 92, f"am Rand: {min(ps2)}..{max(ps2)}"
    diffs = [abs(ps2[i+1] - ps2[i]) for i in range(len(ps2)-1)]
    assert max(diffs) <= 12, f"Sprung zu gross: {max(diffs)}"


def test_keys_patterns_never_produce_float_ticks():
    # Regression: fraktionale Beats (1.5) duerfen keinen Float-Tick erzeugen
    # (mido verlangt int). Auch mit Pool + Seed.
    scale = MODES["dorian"]
    root = note_name_to_midi("A")
    patterns = [
        [{"beat": 0.0, "dur": 0.5, "tone": 0}],
        [{"beat": 1.5, "dur": 0.5, "tone": 1}],
        [{"beat": 3.5, "dur": 0.25, "tone": 2}],
    ]
    notes, _ = keys_notes(scale, root, 12, [0], (36, 96),
                          keys_patterns=patterns, seed=7)
    assert notes, "keine Noten erzeugt"
    assert all(isinstance(ev.start, int) for ev in notes)
    assert all(isinstance(ev.duration, int) for ev in notes)


def test_chord_boost_multiplies_to_chord_tones():
    states = [60, 62, 64]
    weights = {(a, b): 10.0 for a in states for b in states}
    chain = MarkovChain(states, weights)
    boosted = chain.with_chord_boost({62}, 100.0)
    # Übergang zu 62 wird multipliziert, Selbstschleife bleibt
    assert boosted.weights[(60, 62)] == 1000.0
    assert boosted.weights[(60, 64)] == 10.0
    assert boosted.weights[(60, 60)] == 10.0
