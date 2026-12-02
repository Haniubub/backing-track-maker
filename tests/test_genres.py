import sys
import os
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
import yaml

from src.genres import load_genre

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
GENRES_DIR = os.path.join(PROJECT_ROOT, "config", "genres")

def _write_genre(name, data):
    path = os.path.join(GENRES_DIR, f"{name}.yaml")
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f)
    return path

def _remove_genre(name):
    path = os.path.join(GENRES_DIR, f"{name}.yaml")
    if os.path.isfile(path):
        os.remove(path)

def test_all_genre_files_load():
    import glob
    for path in glob.glob(os.path.join(GENRES_DIR, "*.yaml")):
        name = os.path.splitext(os.path.basename(path))[0]
        data = load_genre(name)
        assert data["name"] == name


def test_template_default_and_validation():
    data = load_genre("metal_mid")
    assert data.get("template", "metal") == "metal"  # Default ohne Feld
    import pytest
    name = "test_bad_template"
    base = {
        "name": name, "bpm_range": [100, 120],
        "cells_on_kick": {"downpm": 10}, "cells_off_kick": {"downpm": 10},
        "note_len_ratio": 0.5, "velocity": {"down": 100, "up": 80},
        "velocity_jitter": 2, "timing_jitter_ticks": 1,
        "stay_weight": 100, "step_weight": 20, "leap_weight": 5,
        "root_on_downbeat": True, "vocabulary_size": 4,
        "powerchord_prob": 0.5, "octave_prob": 0.0,
        "motif_bars": 2, "variation_prob": 0.2,
        "root_range": [40, 52], "note_range": [40, 59],
        "bass_range": [28, 43], "bass_follow": "exact",
        "bass_velocity_scale": 0.9,
    }
    base["template"] = 42
    _write_genre(name, base)
    try:
        with pytest.raises(ValueError):
            load_genre(name)
    finally:
        _remove_genre(name)


def test_guitar_mode_rejects_unimplemented():
    # Schritt 1: nur "riff" erlaubt. boom_chick ist noch nicht implementiert ->
    # klarer Fehler statt stilles Nichts (sonst traegt man es ein und nichts passiert).
    import pytest
    name = "test_guitar_mode"
    base = {
        "name": name, "bpm_range": [100, 120],
        "cells_on_kick": {"downpm": 10}, "cells_off_kick": {"downpm": 10},
        "note_len_ratio": 0.5, "velocity": {"down": 100, "up": 80},
        "velocity_jitter": 2, "timing_jitter_ticks": 1,
        "stay_weight": 100, "step_weight": 20, "leap_weight": 5,
        "root_on_downbeat": True, "vocabulary_size": 4,
        "powerchord_prob": 0.5, "octave_prob": 0.0,
        "motif_bars": 2, "variation_prob": 0.2,
        "root_range": [40, 52], "note_range": [40, 59],
        "bass_range": [28, 43], "bass_follow": "exact",
        "bass_velocity_scale": 0.9,
    }
    base["guitar_mode"] = "boom_chick"
    _write_genre(name, base)
    try:
        with pytest.raises(ValueError):
            load_genre(name)
    finally:
        _remove_genre(name)
    # "riff" bleibt erlaubt (Neutral)
    base["guitar_mode"] = "riff"
    _write_genre(name, base)
    try:
        data = load_genre(name)
        assert data["guitar_mode"] == "riff"
    finally:
        _remove_genre(name)


def test_chord_qualities_validation():
    name = "test_chord_qualities"
    base = {
        "name": name, "bpm_range": [100, 120],
        "cells_on_kick": {"downpm": 10}, "cells_off_kick": {"downpm": 10},
        "note_len_ratio": 0.5, "velocity": {"down": 100, "up": 80},
        "velocity_jitter": 2, "timing_jitter_ticks": 1,
        "stay_weight": 100, "step_weight": 20, "leap_weight": 5,
        "root_on_downbeat": True, "vocabulary_size": 4,
        "powerchord_prob": 0.5, "octave_prob": 0.0,
        "motif_bars": 2, "variation_prob": 0.2,
        "root_range": [40, 52], "note_range": [40, 59],
        "bass_range": [28, 43], "bass_follow": "exact",
        "bass_velocity_scale": 0.9,
    }
    base["chord_qualities"] = {0: "dom7", 4: "dom7"}
    _write_genre(name, base)
    try:
        data = load_genre(name)
        assert data["chord_qualities"] == {0: "dom7", 4: "dom7"}
    finally:
        _remove_genre(name)

    # Stufen außerhalb 0..6 -> Fehler
    base["chord_qualities"] = {7: "dom7"}
    _write_genre(name, base)
    try:
        with pytest.raises(ValueError):
            load_genre(name)
    finally:
        _remove_genre(name)

    # Unbekannte Qualität -> Fehler
    base["chord_qualities"] = {4: "maj13"}
    _write_genre(name, base)
    try:
        with pytest.raises(ValueError):
            load_genre(name)
    finally:
        _remove_genre(name)


def test_load_valid_genre():
    data = load_genre("metal_mid")
    assert data["name"] == "metal_mid"
    assert data["bpm_range"] == [110, 160]

def test_load_unknown_cell_fails():
    name = "test_unknown_cell"
    data = {
        "name": name,
        "bpm_range": [100, 120],
        "cells_on_kick": {"gallopp": 10},
        "cells_off_kick": {"downpm": 10},
        "note_len_ratio": 0.5,
        "velocity": {"down": 100, "up": 80},
        "velocity_jitter": 2,
        "timing_jitter_ticks": 1,
        "stay_weight": 100,
        "step_weight": 20,
        "leap_weight": 5,
        "root_on_downbeat": True,
        "vocabulary_size": 4,
        "powerchord_prob": 0.5,
        "octave_prob": 0.0,
        "motif_bars": 2,
        "variation_prob": 0.2,
    }
    _write_genre(name, data)
    try:
        with pytest.raises(ValueError):
            load_genre(name)
    finally:
        _remove_genre(name)

def test_load_invalid_note_len_ratio():
    name = "test_invalid_ratio"
    data = {
        "name": name,
        "bpm_range": [100, 120],
        "cells_on_kick": {"downpm": 10},
        "cells_off_kick": {"downpm": 10},
        "note_len_ratio": 1.5,
        "velocity": {"down": 100, "up": 80},
        "velocity_jitter": 2,
        "timing_jitter_ticks": 1,
        "stay_weight": 100,
        "step_weight": 20,
        "leap_weight": 5,
        "root_on_downbeat": True,
        "vocabulary_size": 4,
        "powerchord_prob": 0.5,
        "octave_prob": 0.0,
        "motif_bars": 2,
        "variation_prob": 0.2,
    }
    _write_genre(name, data)
    try:
        with pytest.raises(ValueError):
            load_genre(name)
    finally:
        _remove_genre(name)

def test_load_invalid_motif_bars():
    name = "test_invalid_motif"
    data = {
        "name": name,
        "bpm_range": [100, 120],
        "cells_on_kick": {"downpm": 10},
        "cells_off_kick": {"downpm": 10},
        "note_len_ratio": 0.5,
        "velocity": {"down": 100, "up": 80},
        "velocity_jitter": 2,
        "timing_jitter_ticks": 1,
        "stay_weight": 100,
        "step_weight": 20,
        "leap_weight": 5,
        "root_on_downbeat": True,
        "vocabulary_size": 4,
        "powerchord_prob": 0.5,
        "octave_prob": 0.0,
        "motif_bars": 3,
        "variation_prob": 0.2,
    }
    _write_genre(name, data)
    try:
        with pytest.raises(ValueError):
            load_genre(name)
    finally:
        _remove_genre(name)
