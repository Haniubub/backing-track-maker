import os
import mido

def _drum_beats(midi_path: str, bars: int, ticks_per_beat: int, drum_note: int):
    """Returns a set of beat indices on which drum_note occurs.
    Index 0 = first beat of the first bar.
    Positions are rounded to the nearest beat.
    If the file is missing or does not contain the note, set() is returned."""
    if not os.path.isfile(midi_path):
        return set()

    mid = mido.MidiFile(midi_path)
    file_tpb = mid.ticks_per_beat or ticks_per_beat
    beats_in_bar = set()
    for track in mid.tracks:
        abs_time = 0
        for msg in track:
            abs_time += msg.time
            if msg.type == 'note_on' and msg.note == drum_note and msg.velocity > 0:
                # beat in the file's own tpb, then bar position
                beat = round(abs_time / file_tpb)
                beat_in_bar = beat % 4
                beats_in_bar.add(beat_in_bar)

    if not beats_in_bar:
        return set()

    # repeat across the number of bars
    result = set()
    for bar in range(bars):
        for beat_in_bar in beats_in_bar:
            result.add(bar * 4 + beat_in_bar)
    return result


def kick_beats(midi_path: str, bars: int, ticks_per_beat: int = 480, kick_note: int = 36):
    """Beat indices with kick drum (36)."""
    return _drum_beats(midi_path, bars, ticks_per_beat, kick_note)


def snare_beats(midi_path: str, bars: int, ticks_per_beat: int = 480, snare_note: int = 38):
    """Beat indices with snare (38)."""
    return _drum_beats(midi_path, bars, ticks_per_beat, snare_note)
