import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.groove_analysis import kick_beats, snare_beats

def test_kick_at_tick_470_rounds_to_beat_1():
    # Erzeuge eine temporäre MIDI-Datei mit einer Kick bei Tick 470
    import mido
    mid = mido.MidiFile(type=1, ticks_per_beat=480)
    track = mido.MidiTrack()
    mid.tracks.append(track)
    track.append(mido.Message('note_on', note=36, velocity=100, time=470))
    track.append(mido.Message('note_off', note=36, velocity=100, time=10))
    path = "/tmp/test_kick_470.mid"
    mid.save(path)
    beats = kick_beats(path, 1, ticks_per_beat=480)
    assert beats == {1}

def test_missing_file_returns_empty_set():
    beats = kick_beats("/nonexistent/path.mid", 1)
    assert beats == set()

def test_snare_at_tick_950_rounds_to_beat_2():
    import mido
    mid = mido.MidiFile(type=1, ticks_per_beat=480)
    track = mido.MidiTrack()
    mid.tracks.append(track)
    track.append(mido.Message('note_on', note=38, velocity=100, time=950))
    track.append(mido.Message('note_off', note=38, velocity=100, time=10))
    path = "/tmp/test_snare_950.mid"
    mid.save(path)
    beats = snare_beats(path, 1, ticks_per_beat=480)
    assert beats == {2}

def test_real_groove_has_kicks():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "grooves", "own_metal_8.mid")
    beats = kick_beats(path, 1)
    assert len(beats) > 0
