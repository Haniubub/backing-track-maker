import sys
import os
import mido

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.groove_builder import build_groove, build_all
from src.groove_analysis import kick_beats, snare_beats


def _note_times(path, note):
    mid = mido.MidiFile(path)
    tpb = mid.ticks_per_beat
    times = []
    for tr in mid.tracks:
        t = 0
        for m in tr:
            t += m.time
            if m.type == "note_on" and m.note == note and m.velocity > 0:
                times.append(t / tpb)  # in Beats
    return times


def test_build_groove_metal_8():
    spec = {
        "kick": [0, 2.5],
        "snare": [1, 3],
        "hihat": {"step": 0.5, "velocity": 95, "accent": {"at": [0, 2], "velocity": 110}},
        "crash": [0],
    }
    path = "/tmp/btm_own_metal_8.mid"
    build_groove(spec, path)
    kicks = _note_times(path, 36)
    snares = _note_times(path, 38)
    assert kicks == [0, 2.5]
    assert snares == [1, 3]
    # 8tel Hi-Hat = 8 Noten
    hats = _note_times(path, 42)
    assert len(hats) == 8


def test_build_all_from_specs():
    import yaml
    with open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "grooves.yaml")) as f:
        specs = yaml.safe_load(f)
    assert len(specs) >= 6
    for name in ("own_metal_8", "own_metal_16", "own_ride", "own_punk", "own_doom", "own_ballad"):
        assert name in specs


def test_own_metal_8_analysis():
    # Die Engine muss die eigenen Grooves genauso analysieren können
    path = "grooves/own_metal_8.mid"
    kicks = kick_beats(path, 1)
    snares = snare_beats(path, 1)
    assert 0 in kicks and 2 in kicks   # Kick auf Schlag 1 und 3
    assert 1 in snares and 3 in snares  # Snare auf 2 und 4
