from typing import List, Tuple

# name -> Liste von (offset_in_beat, stroke) – oder mit expliziter Notenlaenge
# (offset, stroke, length_in_beats). Die Laenge steht an der Note (MMA-Modell),
# nicht am Muster: eine Haltenote (z.B. hold4 = 4 Schlaenge) klingt ihre volle
# Laenge, egal wie note_len_ratio gesetzt ist.
CELLS = {
    "rest":      [],
    "sustain":   [(0.0, "down")],                                    # ein Ton ueber den ganzen Schlag
    "downpm":    [(0.0, "down"), (0.5, "down")],                     # gerade Achtel
    "updown":    [(0.0, "down"), (0.25, "up"),
                  (0.5, "down"), (0.75, "up")],                      # Sechzehntel
    "gallop":    [(0.0, "down"), (0.5, "down"), (0.75, "up")],
    "revgallop": [(0.0, "down"), (0.25, "up"), (0.5, "down")],
    "triplet":   [(0.0, "down"), (1/3, "up"), (2/3, "down")],        # fuer Shuffle-Genres
    "skank":     [(0.5, "down")],                                     # Offbeat (Reggae/Ska)
    "hold2":     [(0.0, "down", 2.0)],                                # NEU: 2 Schlaenge
    "hold4":     [(0.0, "down", 4.0)],                                # NEU: 4 Schlaenge (Takt)
}


def cell_span(cell_name: str) -> int:
    """Beat-Umfang einer Zelle (wie weit sie den Takt belegt).

    Default 1 Schlag (Zellen laufen innerhalb eines Beats). Zellen, deren
    Anschlaege eine explizite Notenlaenge tragen (hold2/hold4), belegen
    entsprechend mehr. Der Motiv-Loop rueckt um diesen Umfang weiter.
    """
    strokes = CELLS.get(cell_name, [])
    if not strokes or cell_name == "sustain":
        return 1  # rest = ein Schlag Stille
    max_end = 0.0
    for i, s in enumerate(strokes):
        offset = s[0]
        if len(s) > 2:
            end = offset + s[2]  # explizite Laenge (in Schlaegen)
        else:
            end = strokes[i + 1][0] if i + 1 < len(strokes) else 1.0
        max_end = max(max_end, end)
    return int(round(max_end))


def cell_events(cell_name: str,
                beat_start_ticks: int,
                ticks_per_beat: int,
                note_len_ratio: float) -> List[Tuple[int, int, str]]:
    """Gibt [(start_ticks, duration_ticks, stroke)] fuer eine Zelle zurueck.

    Ein Anschlag ist (offset_in_beat, stroke) - oder mit expliziter
    Notenlaenge (offset, stroke, length_in_beats). Die Laenge steht an der
    Note (MMA-Modell), nicht am Muster, und ignoriert note_len_ratio:
    eine Haltenote haelt einfach ihre volle Laenge.
    """
    if cell_name not in CELLS:
        raise ValueError(f"Unknown cell: {cell_name}")

    strokes = CELLS[cell_name]
    if not strokes:
        return []

    # Fuer sustain ist die Dauer immer ein voller Schlag,
    # note_len_ratio wird hier bewusst ignoriert.
    if cell_name == "sustain":
        return [(beat_start_ticks, ticks_per_beat, "down")]

    events = []
    for i, stroke_spec in enumerate(strokes):
        offset = stroke_spec[0]
        stroke = stroke_spec[1]
        explicit_len = stroke_spec[2] if len(stroke_spec) > 2 else None
        start = beat_start_ticks + int(round(offset * ticks_per_beat))
        if explicit_len is not None:
            # Haltenote: volle Laenge, nicht durch note_len_ratio gekuerzt
            duration = int(round(explicit_len * ticks_per_beat))
        elif i + 1 < len(strokes):
            next_offset = strokes[i + 1][0]
            duration = int(round((next_offset - offset) * ticks_per_beat * note_len_ratio))
        else:
            duration = int(round((1.0 - offset) * ticks_per_beat * note_len_ratio))
        duration = max(1, duration)
        events.append((start, duration, stroke))

    return events
