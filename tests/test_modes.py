import os
import sys
import yaml
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.modes import load_mode, load_all_modes

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
MODES_PATH = os.path.join(PROJECT_ROOT, "config", "modes.yaml")


def _write_modes(data):
    with open(MODES_PATH, "w", encoding="utf-8") as f:
        yaml.dump(data, f)


def _read_original_modes():
    if os.path.isfile(MODES_PATH):
        with open(MODES_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return None


def _restore_modes(original):
    if original is None:
        if os.path.isfile(MODES_PATH):
            os.remove(MODES_PATH)
    else:
        with open(MODES_PATH, "w", encoding="utf-8") as f:
            f.write(original)


def test_valid_mode_loads():
    original = _read_original_modes()
    try:
        data = {
            "test_mode": {
                "intervals": [0, 2, 4, 5, 7, 9, 10],
                "characteristic": [9],
                "boost": 2.5,
                "stay_on_characteristic": 0.25,
                "return_to_root": 2.0,
            }
        }
        _write_modes(data)
        mode = load_mode("test_mode")
        assert mode["intervals"] == [0, 2, 4, 5, 7, 9, 10]
        assert mode["characteristic"] == [9]
        assert mode["boost"] == 2.5
    finally:
        _restore_modes(original)


def test_unsorted_intervals_fail():
    original = _read_original_modes()
    try:
        data = {
            "test_mode": {
                "intervals": [0, 4, 2, 5, 7, 9, 10],
                "characteristic": [9],
                "boost": 2.5,
                "stay_on_characteristic": 0.25,
                "return_to_root": 2.0,
            }
        }
        _write_modes(data)
        with pytest.raises(ValueError):
            load_mode("test_mode")
    finally:
        _restore_modes(original)


def test_intervals_without_leading_zero_fail():
    original = _read_original_modes()
    try:
        data = {
            "test_mode": {
                "intervals": [2, 4, 5, 7, 9, 10],
                "characteristic": [9],
                "boost": 2.5,
                "stay_on_characteristic": 0.25,
                "return_to_root": 2.0,
            }
        }
        _write_modes(data)
        with pytest.raises(ValueError):
            load_mode("test_mode")
    finally:
        _restore_modes(original)


def test_characteristic_outside_intervals_fail():
    original = _read_original_modes()
    try:
        data = {
            "test_mode": {
                "intervals": [0, 2, 4, 5, 7, 9, 10],
                "characteristic": [11],
                "boost": 2.5,
                "stay_on_characteristic": 0.25,
                "return_to_root": 2.0,
            }
        }
        _write_modes(data)
        with pytest.raises(ValueError):
            load_mode("test_mode")
    finally:
        _restore_modes(original)


def test_characteristic_zero_fail():
    original = _read_original_modes()
    try:
        data = {
            "test_mode": {
                "intervals": [0, 2, 4, 5, 7, 9, 10],
                "characteristic": [0],
                "boost": 2.5,
                "stay_on_characteristic": 0.25,
                "return_to_root": 2.0,
            }
        }
        _write_modes(data)
        with pytest.raises(ValueError):
            load_mode("test_mode")
    finally:
        _restore_modes(original)


def test_boost_zero_fail():
    original = _read_original_modes()
    try:
        data = {
            "test_mode": {
                "intervals": [0, 2, 4, 5, 7, 9, 10],
                "characteristic": [9],
                "boost": 0,
            }
        }
        _write_modes(data)
        with pytest.raises(ValueError):
            load_mode("test_mode")
    finally:
        _restore_modes(original)
