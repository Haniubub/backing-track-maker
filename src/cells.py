from typing import List, Tuple

# name -> list of (offset_in_beat, stroke) – or with an explicit note length
# (offset, stroke, length_in_beats). The length belongs to the note (MMA model),
# not to the pattern: a held note (e.g. hold4 = 4 beats) rings for its full
# length, regardless of note_len_ratio.
CELLS = {
    "rest":      [],
    "sustain":   [(0.0, "down")],                                    # one note across the whole beat
    "downpm":    [(0.0, "down"), (0.5, "down")],                     # straight eighths
    "updown":    [(0.0, "down"), (0.25, "up"),
                  (0.5, "down"), (0.75, "up")],                      # sixteenths
    "gallop":    [(0.0, "down"), (0.5, "down"), (0.75, "up")],
    "revgallop": [(0.0, "down"), (0.25, "up"), (0.5, "down")],
    "triplet":   [(0.0, "down"), (1/3, "up"), (2/3, "down")],        # for shuffle genres
    "skank":     [(0.5, "down")],                                     # offbeat (reggae/ska)
    "hold2":     [(0.0, "down", 2.0)],                                # NEW: 2 beats
    "hold4":     [(0.0, "down", 4.0)],                                # NEW: 4 beats (bar)
}


def cell_span(cell_name: str) -> int:
    """Beat span of a cell (how far it occupies the bar).

    Default 1 beat (cells run within one beat). Cells whose
    strokes carry an explicit note length (hold2/hold4) occupy
    correspondingly more. The motif loop advances by this span.
    """
    strokes = CELLS.get(cell_name, [])
    if not strokes or cell_name == "sustain":
        return 1  # rest = one beat of silence
    max_end = 0.0
    for i, s in enumerate(strokes):
        offset = s[0]
        if len(s) > 2:
            end = offset + s[2]  # explicit length (in beats)
        else:
            end = strokes[i + 1][0] if i + 1 < len(strokes) else 1.0
        max_end = max(max_end, end)
    return int(round(max_end))


def cell_events(cell_name: str,
                beat_start_ticks: int,
                ticks_per_beat: int,
                note_len_ratio: float) -> List[Tuple[int, int, str]]:
    """Returns [(start_ticks, duration_ticks, stroke)] for a cell.

    A stroke is (offset_in_beat, stroke) - or with an explicit
    note length (offset, stroke, length_in_beats). The length belongs to the
    note (MMA model), not to the pattern, and ignores note_len_ratio:
    a held note simply holds its full length.
    """
    if cell_name not in CELLS:
        raise ValueError(f"Unknown cell: {cell_name}")

    strokes = CELLS[cell_name]
    if not strokes:
        return []

    # For sustain the duration is always a full beat,
    # note_len_ratio is deliberately ignored here.
    if cell_name == "sustain":
        return [(beat_start_ticks, ticks_per_beat, "down")]

    events = []
    for i, stroke_spec in enumerate(strokes):
        offset = stroke_spec[0]
        stroke = stroke_spec[1]
        explicit_len = stroke_spec[2] if len(stroke_spec) > 2 else None
        start = beat_start_ticks + int(round(offset * ticks_per_beat))
        if explicit_len is not None:
            # Held note: full length, not shortened by note_len_ratio
            duration = int(round(explicit_len * ticks_per_beat))
        elif i + 1 < len(strokes):
            next_offset = strokes[i + 1][0]
            duration = int(round((next_offset - offset) * ticks_per_beat * note_len_ratio))
        else:
            duration = int(round((1.0 - offset) * ticks_per_beat * note_len_ratio))
        duration = max(1, duration)
        events.append((start, duration, stroke))

    return events
