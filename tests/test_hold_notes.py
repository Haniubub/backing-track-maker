import sys
import os
import random
import statistics

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.riff import generate_riff, cell_events, _apply_jitter
from src.model import NoteEvent
from src.cells import cell_span
from src.genres import load_genre
from src.arrange import build_track


def _doom_track(seed=99):
    genre = load_genre("doom")
    return build_track(genre, "phrygian_dominant", "C", seed, "grooves", bpm=55)


def test_hold_never_crosses_bar():
    # Taktgrenzen-Garantie: kein Gitarren-Event reicht ueber seine Taktgrenze
    # (Motiv-Kopie; eine Haltenote, die in den naechsten Takt griffe, wuerde
    # beim Kopieren mit sich selbst kollidieren).
    track = _doom_track()
    tpb = 480
    bar = 4 * tpb
    for ev in track["gtr_l"]:
        bar_start = (ev.start // bar) * bar
        assert ev.start + ev.duration <= bar_start + bar,             f"Event ueber Taktgrenze: start={ev.start} dur={ev.duration}"


def test_hold4_only_on_downbeat():
    # Haltenoten stehen auf der "Eins" (Schlag 0) bzw. "Drei" (Schlag 2):
    # hold4 (4 Schlaenge) nur auf Schlag 0, hold2 (2 Schlaenge) auf 0 oder 2.
    track = _doom_track()
    tpb = 480
    bar = 4 * tpb
    for ev in track["gtr_l"]:
        in_bar = ev.start % bar
        if ev.duration == 4 * tpb:          # hold4
            assert in_bar == 0,                 f"hold4 beginnt auf Schlag {in_bar/tpb}: start={ev.start}"
        elif ev.duration == 2 * tpb:        # hold2
            assert in_bar in (0, 2 * tpb),                 f"hold2 beginnt auf Schlag {in_bar/tpb}: start={ev.start}"


def test_doom_median_duration():
    # DER Ergebnis-Test von Phase 1: Doom muss lange, klingende Noten haben –
    # die mediane Gitarren-Notendauer liegt ueber 2 Schlaegen.
    # Der Einzelwert haengt vom Seed ab (hold4/hold2-Auswahl): Seed 99 -> 1920,
    # aber z.B. Seed 1 -> 960, Seed 11/14/16 -> 960 (19 von 120 Seeds <= 2
    # Schlaenge). Ein Test, der auf genau einen passenden Seed eingestellt ist,
    # waere eine falsche Zusicherung (siehe Pruefbericht Check 4). Deshalb wird
    # ueber einen Seed-Sweep gepoolt: der gepoolte Median aller Gitarren-Noten
    # aus den Seeds 1..24 liegt stabil ueber 2 Schlaegen (1920 Ticks).
    tpb = 480
    pool = []
    for seed in range(1, 25):
        track = _doom_track(seed)
        pool.extend(e.duration for e in track["gtr_l"])
    med = statistics.median(pool)
    assert med > 2 * tpb,         f"doom gepoolte mediane Notendauer {med} Ticks <= 2 Schlaegen ({2*tpb})"


def test_hold_survives_resolve_overlaps():
    # Eine Haltenote, die an einen gleich hohen Nachbar-Ton angrenzt, behaelt
    # >= 95% Laenge nach _resolve_overlaps (die Taktgrenze verhindert echte
    # Ueberlappung; nur Jitter-kleine Koellisionen werden gekuerzt).
    genre = load_genre("doom")
    genre["timing_jitter_ticks"] = 0
    evs = cell_events("hold4", 0, 480, 1.0)
    notes = [NoteEvent(start=s, duration=d, pitch=69, velocity=100)
             for s, d, _ in evs]
    notes.append(NoteEvent(start=4 * 480, duration=4 * 480,
                           pitch=69, velocity=100))   # Nachbar-Ton, gleiche Hoehe
    out = _apply_jitter(notes, genre, random.Random(42))
    assert out[0].duration >= 4 * 480 * 0.95,         f"hold4 gekuerzt auf {out[0].duration} (>= {int(4*480*0.95)})"


def test_hold_cell_span_values():
    # Zell-Umfang: Haltenoten belegen ihre volle Laenge (Schrittweite im Loop).
    assert cell_span("hold4") == 4
    assert cell_span("hold2") == 2
    assert cell_span("sustain") == 1
