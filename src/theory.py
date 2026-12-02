import re

from .modes import load_all_modes

MODES = {name: data["intervals"] for name, data in load_all_modes().items()}

RANGES = {
    "bass":   (28, 67),   # E1 bis G4
    "guitar": (40, 59),   # E2 bis B3 (Standardbereich, wird durch Genre überschrieben)
    "keys":   (36, 96),   # C2 bis C7
}

_NOTE_VALUES = {
    'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11
}


def note_name_to_midi(name: str) -> int:
    """Converts a note name like 'A', 'C#', 'F' to MIDI number (default octave 4)."""
    name = name.strip()
    match = re.fullmatch(r'([A-Ga-g])([#b]?)', name)
    if not match:
        raise ValueError(f"Invalid note name: {name}")

    letter = match.group(1).upper()
    accidental = match.group(2)
    semitone = _NOTE_VALUES[letter]
    if accidental == '#':
        semitone += 1
    elif accidental == 'b':
        semitone -= 1

    # Default octave = 4, so A4 = 69, C4 = 60, etc.
    return 12 * (4 + 1) + semitone


def clamp_to_range(notes, low: int, high: int):
    """Clamp notes to the given range."""
    result = []
    for note in notes:
        while note < low:
            note += 12
        while note > high:
            note -= 12
        result.append(note)
    return result
