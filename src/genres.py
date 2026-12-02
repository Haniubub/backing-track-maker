import os
import yaml

from .cells import CELLS
from .harmony import CHORD_QUALITIES

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_genre(name: str):
    """Loads config/genres/<name>.yaml, validates required fields,
    raises ValueError for unknown cell names or invalid values."""
    path = os.path.join(PROJECT_ROOT, "config", "genres", f"{name}.yaml")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Genre file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    # required fields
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

    # validate cell names
    valid_cells = set(CELLS.keys())
    for section in ("cells_on_kick", "cells_off_kick", "cells_on_snare"):
        if section not in data:
            continue
        for cell_name in data[section]:
            if cell_name not in valid_cells:
                raise ValueError(f"Unknown cell name '{cell_name}' in genre '{name}'")

    # value ranges
    if not (0.0 <= data["note_len_ratio"] <= 1.0):
        raise ValueError(f"note_len_ratio must be between 0 and 1 in genre '{name}'")

    # motif_bars must be a power of two (1,2,4,8,...)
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

    # validate root_range and note_range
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

    # validate bass_range
    bass_range = data["bass_range"]
    if not isinstance(bass_range, list) or len(bass_range) != 2:
        raise ValueError(f"bass_range must be a list of two numbers in genre '{name}'")
    if not all(isinstance(x, (int, float)) for x in bass_range):
        raise ValueError(f"bass_range must contain numbers in genre '{name}'")
    if bass_range[0] >= bass_range[1]:
        raise ValueError(f"bass_range must have first value less than second in genre '{name}'")

    # validate bass_follow
    bass_follow = data["bass_follow"]
    if bass_follow not in ("exact", "beat"):
        raise ValueError(f"bass_follow must be 'exact' or 'beat' in genre '{name}'")

    # validate bass_velocity_scale
    bass_vel_scale = data["bass_velocity_scale"]
    if not isinstance(bass_vel_scale, (int, float)):
        raise ValueError(f"bass_velocity_scale must be a number in genre '{name}'")
    if not (0.0 <= bass_vel_scale <= 1.0):
        raise ValueError(f"bass_velocity_scale must be between 0 and 1 in genre '{name}'")

    # progression (optional): chord progression as a list of scale degrees (0..6)
    progression = data.get("progression", [0])
    if not isinstance(progression, list) or len(progression) == 0:
        raise ValueError(f"progression must be a non-empty list in genre '{name}'")
    if not all(isinstance(x, int) and 0 <= x <= 6 for x in progression):
        raise ValueError(f"progression must contain integers 0..6 in genre '{name}'")

    # chord_boost (optional): factor for transitions to chord tones
    chord_boost = data.get("chord_boost", 3.0)
    if not isinstance(chord_boost, (int, float)) or chord_boost <= 0:
        raise ValueError(f"chord_boost must be a positive number in genre '{name}'")

    # cadence_boost (optional): factor for the cadence approach at the end of a phrase
    cadence_boost = data.get("cadence_boost", 50.0)
    if not isinstance(cadence_boost, (int, float)) or cadence_boost <= 0:
        raise ValueError(f"cadence_boost must be a positive number in genre '{name}'")

    # cadence_cell (optional): cell on the last beat of the phrase
    cadence_cell = data.get("cadence_cell", "sustain")
    if cadence_cell not in valid_cells:
        raise ValueError(f"Unknown cadence_cell '{cadence_cell}' in genre '{name}'")

    # pitch_accent_coupling (optional): strength of the rhythm-pitch coupling
    coupling = data.get("pitch_accent_coupling", 0.0)
    if not isinstance(coupling, (int, float)) or not (0.0 <= coupling <= 1.0):
        raise ValueError(f"pitch_accent_coupling must be between 0 and 1 in genre '{name}'")

    # contour_bias (optional): contour bigram (0=neutral, >0=runs, <0=arches)
    contour_bias = data.get("contour_bias", 0.0)
    if not isinstance(contour_bias, (int, float)):
        raise ValueError(f"contour_bias must be a number in genre '{name}'")

    # template (optional): which REAPER template (templates/<name>.RPP)
    # is used for rendering – e.g. "metal" or "funk".
    template = data.get("template", "metal")
    if not isinstance(template, str) or not template:
        raise ValueError(f"template must be a non-empty string in genre '{name}'")

    # keys_voicing (optional): only "triad" is implemented, the rest follows later.
    keys_voicing = data.get("keys_voicing", "triad")
    if keys_voicing not in ("triad", "raw"):
        raise ValueError(
            f"keys_voicing '{keys_voicing}' not implemented in genre '{name}' (only 'triad', 'raw')")

    # chord_qualities (optional): scale degree (0..6) -> chord quality,
    # e.g. {0: dom7, 3: dom7, 4: dom7}. Degree-based, NOT absolute:
    # the same mapping applies in every mode and every key. All degrees
    # not listed stay diatonic triads.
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

    # keys_pattern (optional): fixed keys figure (stabs/comping).
    # keys_patterns (optional): POOL of figures – the seed picks one per bar.
    # Both: list of {beat, dur, tone}. Without the field: quarter-note arpeggio.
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

    # beat_velocity (optional): accent profile of the 4 beats in a bar
    beat_velocity = data.get("beat_velocity", [1.0, 1.0, 1.0, 1.0])
    if not isinstance(beat_velocity, list) or len(beat_velocity) != 4:
        raise ValueError(f"beat_velocity must be a list of 4 numbers in genre '{name}'")
    if not all(isinstance(x, (int, float)) and x > 0 for x in beat_velocity):
        raise ValueError(f"beat_velocity must contain positive numbers in genre '{name}'")

    # fill_every (optional): periodic drum fills, last bar of every phrase
    # (within the section). fill_at_section_end: fill before a section change.
    fill_every = data.get("fill_every")
    if fill_every is not None:
        if not isinstance(fill_every, int) or fill_every < 1:
            raise ValueError(f"fill_every must be a positive int in genre '{name}'")
    fill_at_section_end = data.get("fill_at_section_end", True)
    if not isinstance(fill_at_section_end, bool):
        raise ValueError(f"fill_at_section_end must be a bool in genre '{name}'")

    # ring_out_bars (optional): ring-out bars in the last section – the bass
    # holds the final note across these bars (sustained) instead of playing quarters.
    ring_out_bars = data.get("ring_out_bars", 0)
    if not isinstance(ring_out_bars, int) or ring_out_bars < 0:
        raise ValueError(f"ring_out_bars must be a non-negative int in genre '{name}'")

    # outro_taper_bars (optional): bars before the ring-out in which the riff
    # is thinned out (denser run-up to the end). Default 0 = current behaviour.
    outro_taper_bars = data.get("outro_taper_bars", 0)
    if not isinstance(outro_taper_bars, int) or outro_taper_bars < 0:
        raise ValueError(f"outro_taper_bars must be a non-negative int in genre '{name}'")

    # outro_fill_bars (optional): bars before the ring-out that are a (double-length)
    # drum fill – emphasis instead of pulling back (metal convention). With > 0
    # the taper is not applied. Default 1.
    outro_fill_bars = data.get("outro_fill_bars", 1)
    if not isinstance(outro_fill_bars, int) or outro_fill_bars < 1:
        raise ValueError(f"outro_fill_bars must be a positive int in genre '{name}'")

    # guitar_mode (optional): how the guitar plays – "riff" (the current line).
    # Step 1 allows ONLY "riff". boom_chick/offbeat/stabs come in later
    # steps; unknown values are REJECTED so that nobody enters a
    # not-yet-implemented mode and silently nothing happens.
    guitar_mode = data.get("guitar_mode", "riff")
    if guitar_mode not in ("riff",):
        raise ValueError(
            f"guitar_mode '{guitar_mode}' not implemented in genre '{name}' "
            f"(only 'riff'; boom_chick/offbeat/stabs come later)")

    return data
