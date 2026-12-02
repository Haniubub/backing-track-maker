from dataclasses import dataclass

@dataclass(frozen=True)
class NoteEvent:
    start: int        # absolute Position in Ticks
    duration: int     # Länge in Ticks
    pitch: int        # MIDI-Notennummer
    velocity: int     # 1..127
