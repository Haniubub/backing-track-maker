import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.voicing import voice_lead


def test_common_tones_stay():
    # C-E-G -> F-A-C (C-Dur -> F-Dur): das gemeinsame C bleibt liegen
    result = voice_lead([60, 64, 67], [0, 5, 9], 48, 76)
    assert 60 in result, f"C (60) muss liegen bleiben, Ergebnis: {result}"


def test_minimal_movement_reference():
    # Von Hand gerechnet: C-E-G [60,64,67] -> F-A-C.
    # C bleibt 60 (Abstand 0), F naechste Lage 65 (Abstand 1 zu 64),
    # A naechste Lage 69 (Abstand 2 zu 67). Summe 3, kompakt.
    result = voice_lead([60, 64, 67], [0, 5, 9], 48, 76)
    assert result == [60, 65, 69], f"Erwartet [60, 65, 69], bekam {result}"


def test_all_in_range():
    result = voice_lead([60, 64, 67], [0, 5, 9], 48, 76)
    assert all(48 <= n <= 76 for n in result)


def test_none_prev_mid_range():
    # Erster Akkord: mittlere Lage um die Mitte (62) des Bereichs
    result = voice_lead(None, [0, 4, 7], 48, 76)
    mid = (48 + 76) / 2.0
    assert all(abs(n - mid) < 12 for n in result), f"Nicht mittig: {result}"


def test_four_note_chord_minimal_movement():
    # C7 [60,64,67,70] -> G7 (G,B,D,F) in [48,76]:
    # D/F/G liegen, B rückt nach -> [62,65,67,71] (Gesamtbewegung 4)
    result = voice_lead([60, 64, 67, 70], [7, 11, 2, 5], 48, 76)
    assert result == [62, 65, 67, 71]


def test_three_to_four_notes_clusters_extra():
    # C-Dur [60,64,67] -> C7 (C,E,G,Bb): gemeinsame Töne liegen,
    # die zusätzliche Septime legt sich daneben -> [60,64,67,70]
    result = voice_lead([60, 64, 67], [0, 4, 7, 10], 48, 76)
    assert result == [60, 64, 67, 70]


def test_deterministic_and_sorted():
    a = voice_lead([60, 64, 67], [0, 5, 9], 48, 76)
    b = voice_lead([60, 64, 67], [0, 5, 9], 48, 76)
    assert a == b
    assert a == sorted(a)
