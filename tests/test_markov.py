import sys
import os
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.markov import MarkovChain

def test_row_sums_normalize():
    states = ["A", "B", "C"]
    weights = {
        ("A", "A"): 1.0,
        ("A", "B"): 2.0,
        ("A", "C"): 3.0,
        ("B", "A"): 0.5,
        ("B", "B"): 0.5,
        ("C", "C"): 1.0,
    }
    chain = MarkovChain(states, weights)
    # Für jeden Zustand muss die Summe der Gewichte (inkl. temperature) > 0 sein
    for state in states:
        total = 0.0
        for to in states:
            w = chain.weights.get((state, to), 0.0) + chain.temperature
            if w > 0:
                total += w
        assert total > 0

def test_same_seed_same_sequence():
    states = ["A", "B"]
    weights = {
        ("A", "A"): 1.0,
        ("A", "B"): 1.0,
        ("B", "A"): 1.0,
        ("B", "B"): 1.0,
    }
    chain = MarkovChain(states, weights)
    rng1 = random.Random(123)
    rng2 = random.Random(123)
    seq1 = [chain.next("A", rng1) for _ in range(100)]
    seq2 = [chain.next("A", rng2) for _ in range(100)]
    assert seq1 == seq2

def test_restrict_only_allowed():
    states = ["A", "B", "C"]
    weights = {
        ("A", "A"): 1.0,
        ("A", "B"): 1.0,
        ("A", "C"): 1.0,
        ("B", "A"): 1.0,
        ("B", "B"): 1.0,
        ("B", "C"): 1.0,
        ("C", "A"): 1.0,
        ("C", "B"): 1.0,
        ("C", "C"): 1.0,
    }
    chain = MarkovChain(states, weights)
    restricted = chain.restrict({"A", "B"})
    assert set(restricted.states) == {"A", "B"}
    # Alle Übergänge müssen innerhalb der Teilmenge liegen
    for (frm, to) in restricted.weights:
        assert frm in {"A", "B"}
        assert to in {"A", "B"}

def test_temperature_zero_deterministic():
    states = ["A", "B"]
    weights = {
        ("A", "A"): 1.0,
        ("A", "B"): 0.0,
        ("B", "A"): 0.0,
        ("B", "B"): 1.0,
    }
    chain = MarkovChain(states, weights, temperature=0.0)
    rng = random.Random(0)
    # Von A aus muss immer A kommen
    for _ in range(100):
        assert chain.next("A", rng) == "A"
    # Von B aus immer B
    for _ in range(100):
        assert chain.next("B", rng) == "B"

def test_with_contour_modulates_same_direction():
    states = [60, 62, 64]
    weights = {(a, b): 10.0 for a in states for b in states}
    chain = MarkovChain(states, weights)
    up = chain.with_contour(1, 0.5)  # aufwärts-Kontinuität
    # aufwärts (60->62) verstärkt, abwärts (62->60) unverändert
    assert up.weights[(60, 62)] == 15.0
    assert up.weights[(62, 60)] == 10.0
    # Selbstschleife unverändert
    assert up.weights[(60, 60)] == 10.0


def test_with_chord_extension_adds_target_states():
    chain = MarkovChain([60, 64], {(60, 64): 10.0, (64, 60): 5.0})
    ext = chain.with_chord_extension([67, 60], in_weight=3.0, out_weight=2.0)
    assert ext.states == [60, 64, 67]  # 60 schon vorhanden, nur 67 kommt dazu
    assert ext.weights[(60, 67)] == 3.0
    assert ext.weights[(64, 67)] == 3.0
    assert ext.weights[(67, 60)] == 2.0
    assert ext.weights[(67, 64)] == 2.0
    assert ext.weights[(60, 64)] == 10.0  # bestehende Gewichte unverändert
    assert ext.weights.get((67, 67), 0.0) == 0.0  # kein Verweilen


def test_with_chord_extension_neutral_without_new_pitches():
    chain = MarkovChain([60, 64], {(60, 64): 10.0})
    assert chain.with_chord_extension([], 3.0, 2.0) is chain
    assert chain.with_chord_extension([60], 3.0, 2.0) is chain


def test_stay_weight_dominates():
    states = ["A", "B"]
    weights = {
        ("A", "A"): 100.0,
        ("A", "B"): 20.0,
        ("B", "A"): 20.0,
        ("B", "B"): 100.0,
    }
    chain = MarkovChain(states, weights)
    rng = random.Random(7)
    stays = 0
    total = 1000
    current = "A"
    for _ in range(total):
        nxt = chain.next(current, rng)
        if nxt == current:
            stays += 1
        current = nxt
    # Bei 100:20 Gewicht sollte der Anteil deutlich über 50% liegen
    assert stays / total > 0.5
