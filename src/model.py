from dataclasses import dataclass

@dataclass(frozen=True)
class NoteEvent:
    start: int        # absolute position in ticks
    duration: int     # length in ticks
    pitch: int        # MIDI note number
    velocity: int     # 1..127
