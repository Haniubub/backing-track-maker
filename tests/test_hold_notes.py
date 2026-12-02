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
    # Bar-boundary guarantee: no guitar event reaches past its bar boundary
    # (motif copy; a held note reaching into the next bar would
    # collide with itself when copied).
    track = _doom_track()
    tpb = 480
    bar = 4 * tpb
    for ev in track["gtr_l"]:
        bar_start = (ev.start // bar) * bar
        assert ev.start + ev.duration <= bar_start + bar,             f"event crosses the bar boundary: start={ev.start} dur={ev.duration}"


def test_hold4_only_on_downbeat():
    # Held notes sit on the "one" (beat 0) or the "three" (beat 2):
    # hold4 (4 beats) only on beat 0, hold2 (2 beats) on 0 or 2.
    track = _doom_track()
    tpb = 480
    bar = 4 * tpb
    for ev in track["gtr_l"]:
        in_bar = ev.start % bar
        if ev.duration == 4 * tpb:          # hold4
            assert in_bar == 0,                 f"hold4 starts on beat {in_bar/tpb}: start={ev.start}"
        elif ev.duration == 2 * tpb:        # hold2
            assert in_bar in (0, 2 * tpb),                 f"hold2 starts on beat {in_bar/tpb}: start={ev.start}"


def test_doom_median_duration():
    # THE outcome test of phase 1: doom must have long, ringing notes –
    # the median guitar note duration lies above 2 beats.
    # The single value depends on the seed (hold4/hold2 choice): seed 99 -> 1920,
    # but e.g. seed 1 -> 960, seeds 11/14/16 -> 960 (19 of 120 seeds <= 2
    # beats). A test tuned to exactly one matching seed
    # would be a false assurance (see review report check 4). That is why it is
    # pooled over a seed sweep: the pooled median of all guitar notes
    # from seeds 1..24 lies stably above 2 beats (1920 ticks).
    tpb = 480
    pool = []
    for seed in range(1, 25):
        track = _doom_track(seed)
        pool.extend(e.duration for e in track["gtr_l"])
    med = statistics.median(pool)
    assert med > 2 * tpb,         f"doom pooled median note duration {med} ticks <= 2 beats ({2*tpb})"


def test_hold_survives_resolve_overlaps():
    # A held note adjacent to a neighbouring note of the same pitch keeps
    # >= 95% of its length after _resolve_overlaps (the bar boundary prevents real
    # overlap; only jitter-sized collisions are shortened).
    genre = load_genre("doom")
    genre["timing_jitter_ticks"] = 0
    evs = cell_events("hold4", 0, 480, 1.0)
    notes = [NoteEvent(start=s, duration=d, pitch=69, velocity=100)
             for s, d, _ in evs]
    notes.append(NoteEvent(start=4 * 480, duration=4 * 480,
                           pitch=69, velocity=100))   # neighbouring note, same pitch
    out = _apply_jitter(notes, genre, random.Random(42))
    assert out[0].duration >= 4 * 480 * 0.95,         f"hold4 shortened to {out[0].duration} (>= {int(4*480*0.95)})"


def test_hold_cell_span_values():
    # Cell span: held notes occupy their full length (step size in the loop).
    assert cell_span("hold4") == 4
    assert cell_span("hold2") == 2
    assert cell_span("sustain") == 1
