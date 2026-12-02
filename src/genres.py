import os
import yaml

from .cells import CELLS
from .harmony import CHORD_QUALITIES

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_genre(name: str):
    """Lädt config/genres/<name>.yaml, validiert Pflichtfelder,
    wirft ValueError bei unbekannten Zellennamen oder ungültigen Werten."""
    path = os.path.join(PROJECT_ROOT, "config", "genres", f"{name}.yaml")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Genre file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    # Pflichtfelder
    required = ["name", "bpm_range", "cells_on_kick", "cells_off_kick",
                "note_len_ratio", "velocity", "velocity_jitter",
                "timing_jitter_ticks", "stay_weight", "step_weight",
                "leap_weight", "root_on_downbeat", "vocabulary_size",
                "powerchord_prob", "octave_prob", "motif_bars",
                "variation_prob", "root_range", "note_range",
                "bass_range", "bass_follow", "bass_velocity_scale"]
    for field in required:
        if field not in data:
            raise ValueError(f"Missing required field '{field}' in genre '{name}'")

    # Zellennamen validieren
    valid_cells = set(CELLS.keys())
    for section in ("cells_on_kick", "cells_off_kick", "cells_on_snare"):
        if section not in data:
            continue
        for cell_name in data[section]:
            if cell_name not in valid_cells:
                raise ValueError(f"Unknown cell name '{cell_name}' in genre '{name}'")

    # Wertebereiche
    if not (0.0 <= data["note_len_ratio"] <= 1.0):
        raise ValueError(f"note_len_ratio must be between 0 and 1 in genre '{name}'")

    # motif_bars muss eine Zweierpotenz sein (1,2,4,8,...)
    mb = data["motif_bars"]
    if mb <= 0 or (mb & (mb - 1)) != 0:
        raise ValueError(f"motif_bars must be a power of two in genre '{name}'")

    for prob_field in ("powerchord_prob", "octave_prob", "variation_prob"):
        val = data[prob_field]
        if not (0.0 <= val <= 1.0):
            raise ValueError(f"{prob_field} must be between 0 and 1 in genre '{name}'")

    for weight_field in ("stay_weight", "step_weight", "leap_weight",
                         "velocity_jitter", "timing_jitter_ticks"):
        if data[weight_field] < 0:
            raise ValueError(f"{weight_field} must be non-negative in genre '{name}'")

    # root_range und note_range validieren
    for range_field in ("root_range", "note_range"):
        rng = data[range_field]
        if not isinstance(rng, list) or len(rng) != 2:
            raise ValueError(f"{range_field} must be a list of two numbers in genre '{name}'")
        if not all(isinstance(x, (int, float)) for x in rng):
            raise ValueError(f"{range_field} must contain numbers in genre '{name}'")
        if rng[0] >= rng[1]:
            raise ValueError(f"{range_field} must have first value less than second in genre '{name}'")

    root_low, root_high = data["root_range"]
    note_low, note_high = data["note_range"]
    if not (note_low <= root_low and note_high >= root_high):
        raise ValueError(f"note_range must encompass root_range in genre '{name}'")

    # bass_range validieren
    bass_range = data["bass_range"]
    if not isinstance(bass_range, list) or len(bass_range) != 2:
        raise ValueError(f"bass_range must be a list of two numbers in genre '{name}'")
    if not all(isinstance(x, (int, float)) for x in bass_range):
        raise ValueError(f"bass_range must contain numbers in genre '{name}'")
    if bass_range[0] >= bass_range[1]:
        raise ValueError(f"bass_range must have first value less than second in genre '{name}'")

    # bass_follow validieren
    bass_follow = data["bass_follow"]
    if bass_follow not in ("exact", "beat"):
        raise ValueError(f"bass_follow must be 'exact' or 'beat' in genre '{name}'")

    # bass_velocity_scale validieren
    bass_vel_scale = data["bass_velocity_scale"]
    if not isinstance(bass_vel_scale, (int, float)):
        raise ValueError(f"bass_velocity_scale must be a number in genre '{name}'")
    if not (0.0 <= bass_vel_scale <= 1.0):
        raise ValueError(f"bass_velocity_scale must be between 0 and 1 in genre '{name}'")

    # progression (optional): Akkordfolge als Liste von Skalengraden (0..6)
    progression = data.get("progression", [0])
    if not isinstance(progression, list) or len(progression) == 0:
        raise ValueError(f"progression must be a non-empty list in genre '{name}'")
    if not all(isinstance(x, int) and 0 <= x <= 6 for x in progression):
        raise ValueError(f"progression must contain integers 0..6 in genre '{name}'")

    # chord_boost (optional): Faktor für Übergänge zu Akkordtönen
    chord_boost = data.get("chord_boost", 3.0)
    if not isinstance(chord_boost, (int, float)) or chord_boost <= 0:
        raise ValueError(f"chord_boost must be a positive number in genre '{name}'")

    # cadence_boost (optional): Faktor für den Kadenz-Anlauf am Phrasenende
    cadence_boost = data.get("cadence_boost", 50.0)
    if not isinstance(cadence_boost, (int, float)) or cadence_boost <= 0:
        raise ValueError(f"cadence_boost must be a positive number in genre '{name}'")

    # cadence_cell (optional): Zelle auf dem letzten Schlag der Phrase
    cadence_cell = data.get("cadence_cell", "sustain")
    if cadence_cell not in valid_cells:
        raise ValueError(f"Unknown cadence_cell '{cadence_cell}' in genre '{name}'")

    # pitch_accent_coupling (optional): Stärke der Rhythmus-Tonhöhen-Kopplung
    coupling = data.get("pitch_accent_coupling", 0.0)
    if not isinstance(coupling, (int, float)) or not (0.0 <= coupling <= 1.0):
        raise ValueError(f"pitch_accent_coupling must be between 0 and 1 in genre '{name}'")

    # contour_bias (optional): Kontur-Bigramm (0=neutral, >0=Läufe, <0=Bögen)
    contour_bias = data.get("contour_bias", 0.0)
    if not isinstance(contour_bias, (int, float)):
        raise ValueError(f"contour_bias must be a number in genre '{name}'")

    # template (optional): welches REAPER-Template (templates/<name>.RPP)
    # für das Rendering verwendet wird – z.B. "metal" oder "funk".
    template = data.get("template", "metal")
    if not isinstance(template, str) or not template:
        raise ValueError(f"template must be a non-empty string in genre '{name}'")

    # keys_voicing (optional): nur "triad" implementiert, Rest folgt später.
    keys_voicing = data.get("keys_voicing", "triad")
    if keys_voicing not in ("triad", "raw"):
        raise ValueError(
            f"keys_voicing '{keys_voicing}' not implemented in genre '{name}' (only 'triad', 'raw')")

    # chord_qualities (optional): Skalenstufe (0..6) -> Akkord-Qualität,
    # z.B. {0: dom7, 3: dom7, 4: dom7}. Stufenbasiert, NICHT absolut:
    # dieselbe Zuordnung gilt in jedem Modus und jeder Tonart. Alle nicht
    # genannten Stufen bleiben beim diatonischen Dreiklang.
    chord_qualities = data.get("chord_qualities", {})
    if not isinstance(chord_qualities, dict):
        raise ValueError(f"chord_qualities must be a mapping in genre '{name}'")
    for degree, quality in chord_qualities.items():
        if not isinstance(degree, int) or not (0 <= degree <= 6):
            raise ValueError(
                f"chord_qualities keys must be scale degrees 0..6 in genre '{name}'")
        if quality not in CHORD_QUALITIES:
            raise ValueError(
                f"chord_qualities value '{quality}' unknown in genre '{name}' "
                f"(known: {', '.join(sorted(CHORD_QUALITIES))})")

    # keys_pattern (optional): feste Keys-Figur (Stabs/Comping).
    # keys_patterns (optional): POOL von Figuren – der Seed wählt pro Takt.
    # Beide: Liste von {beat, dur, tone}. Ohne Feld: Viertel-Arpeggio.
    def validate_keys_figure(figure, fieldname):
        if figure is None:
            return
        if not isinstance(figure, list) or len(figure) == 0:
            raise ValueError(f"{fieldname} must be a non-empty list in genre '{name}'")
        for p in figure:
            if not isinstance(p, dict):
                raise ValueError(f"{fieldname} entries must be dicts in genre '{name}'")
            for f in ("beat", "dur", "tone"):
                if f not in p:
                    raise ValueError(f"{fieldname} entry missing '{f}' in genre '{name}'")
            beat, dur, tone = p["beat"], p["dur"], p["tone"]
            if not isinstance(beat, (int, float)) or not (0.0 <= beat < 4.0):
                raise ValueError(f"{fieldname} 'beat' must be 0..<4 in genre '{name}'")
            if not isinstance(dur, (int, float)) or dur <= 0:
                raise ValueError(
                    f"{fieldname} 'dur' must be a positive number in genre '{name}'")
            if not isinstance(tone, int) or tone < 0:
                raise ValueError(
                    f"{fieldname} 'tone' must be a non-negative int in genre '{name}'")

    keys_pattern = data.get("keys_pattern")
    validate_keys_figure(keys_pattern, "keys_pattern")
    keys_patterns = data.get("keys_patterns")
    if keys_patterns is not None:
        if not isinstance(keys_patterns, list) or len(keys_patterns) == 0:
            raise ValueError(f"keys_patterns must be a non-empty list in genre '{name}'")
        for figure in keys_patterns:
            validate_keys_figure(figure, "keys_patterns")

    # beat_velocity (optional): Betonungsprofil der 4 Schläge im Takt
    beat_velocity = data.get("beat_velocity", [1.0, 1.0, 1.0, 1.0])
    if not isinstance(beat_velocity, list) or len(beat_velocity) != 4:
        raise ValueError(f"beat_velocity must be a list of 4 numbers in genre '{name}'")
    if not all(isinstance(x, (int, float)) and x > 0 for x in beat_velocity):
        raise ValueError(f"beat_velocity must contain positive numbers in genre '{name}'")

    # fill_every (optional): periodische Drum-Fills, letzter Takt jeder Phrase
    # (innerhalb der Section). fill_at_section_end: Fill vor Section-Wechsel.
    fill_every = data.get("fill_every")
    if fill_every is not None:
        if not isinstance(fill_every, int) or fill_every < 1:
            raise ValueError(f"fill_every must be a positive int in genre '{name}'")
    fill_at_section_end = data.get("fill_at_section_end", True)
    if not isinstance(fill_at_section_end, bool):
        raise ValueError(f"fill_at_section_end must be a bool in genre '{name}'")

    # ring_out_bars (optional): Ausklang-Takte im letzten Abschnitt – der Bass
    # haelt den Schluss-Ton ueber diese Takte (sustained), statt Viertel zu spielen.
    ring_out_bars = data.get("ring_out_bars", 0)
    if not isinstance(ring_out_bars, int) or ring_out_bars < 0:
        raise ValueError(f"ring_out_bars must be a non-negative int in genre '{name}'")

    # outro_taper_bars (optional): Takte vor dem Ring-Out, in denen das Riff
    # ausgeduennn wird (dichter Anlauf zum Ende). Default 0 = heutiges Verhalten.
    outro_taper_bars = data.get("outro_taper_bars", 0)
    if not isinstance(outro_taper_bars, int) or outro_taper_bars < 0:
        raise ValueError(f"outro_taper_bars must be a non-negative int in genre '{name}'")

    # outro_fill_bars (optional): Takte vor dem Ring-Out, die ein (doppelt langer)
    # Drum-Fill sind – Betonung statt Ruecknahme (Metal-Konvention). Bei > 0 wird
    # der Taper nicht angewendet. Default 1.
    outro_fill_bars = data.get("outro_fill_bars", 1)
    if not isinstance(outro_fill_bars, int) or outro_fill_bars < 1:
        raise ValueError(f"outro_fill_bars must be a positive int in genre '{name}'")

    # guitar_mode (optional): wie die Gitarre spielt – "riff" (heutige Linie).
    # Schritt 1 erlaubt NUR "riff". boom_chick/offbeat/stabs kommen in spaeteren
    # Schritten; unbekannte Werte werden ABGELEHNT, damit nicht jemand ein
    # noch-nicht-implementiertes Modus eintraegt und still nichts passiert.
    guitar_mode = data.get("guitar_mode", "riff")
    if guitar_mode not in ("riff",):
        raise ValueError(
            f"guitar_mode '{guitar_mode}' not implemented in genre '{name}' "
            f"(only 'riff'; boom_chick/offbeat/stabs kommen spaeter)")

    return data
