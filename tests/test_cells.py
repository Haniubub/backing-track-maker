import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.cells import CELLS, cell_events, cell_span

def test_all_cells_start_at_zero():
    for name, strokes in CELLS.items():
        if not strokes:
            continue
        if name == "skank":
            # Offbeat-Zelle (Reggae/Ska): beginnt bewusst auf dem Offbeat
            assert strokes[0][0] == 0.5
            continue
        # erste Offset muss 0 sein
        assert strokes[0][0] == 0.0

def test_offsets_in_range():
    for name, strokes in CELLS.items():
        for s in strokes:
            # Offset in Schlaegen, stets innerhalb des ersten Schlags (0.0..<1.0);
            # eine explizite Notenlaenge (3. Tupel) ist die Dauer, kein Offset.
            assert 0.0 <= s[0] < 1.0

def test_cell_events_no_overflow():
    # Keine Note darf ueber den ZELL-Umfang hinausreichen (Taktgrenzen-Sicherheit:
    # Haltenoten duerfen den Takt fuellen, aber nicht in den naechsten reichen).
    tpb = 480
    for name in CELLS:
        span = cell_span(name)
        for ratio in (0.5, 1.0):
            events = cell_events(name, 0, tpb, ratio)
            for start, duration, _ in events:
                assert start + duration <= span * tpb, name


def test_hold_span_beats():
    # Die Haltenoten belegen ihre volle Laenge; normale Zellen einen Schlag.
    assert cell_span("hold4") == 4
    assert cell_span("hold2") == 2
    assert cell_span("downpm") == 1
    assert cell_span("sustain") == 1
    assert cell_span("skank") == 1


def test_hold4_spans_full_bar():
    events = cell_events("hold4", 0, 480, 1.0)
    assert len(events) == 1
    start, duration, stroke = events[0]
    assert start == 0
    assert duration == 4 * 480
    assert stroke == "down"


def test_hold2_spans_two_beats():
    start, duration, _ = cell_events("hold2", 0, 480, 1.0)[0]
    assert start == 0
    assert duration == 2 * 480

def test_sustain_duration_full_beat():
    events = cell_events("sustain", 0, 480, 0.5)
    assert len(events) == 1
    start, duration, stroke = events[0]
    assert start == 0
    assert duration == 480
    assert stroke == "down"
