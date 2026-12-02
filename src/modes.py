import os
import yaml

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODES_PATH = os.path.join(PROJECT_ROOT, "config", "modes.yaml")


def _load_modes_data():
    if not os.path.isfile(MODES_PATH):
        raise FileNotFoundError(f"Modes file not found: {MODES_PATH}")
    with open(MODES_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError("Modes file must contain a mapping of mode names to definitions")
    return data


def _validate_mode(name, mode):
    # intervals
    intervals = mode.get("intervals")
    if not isinstance(intervals, list) or len(intervals) == 0:
        raise ValueError(f"Mode '{name}': 'intervals' must be a non-empty list")
    if not all(isinstance(x, int) for x in intervals):
        raise ValueError(f"Mode '{name}': 'intervals' must contain integers")
    if intervals[0] != 0:
        raise ValueError(f"Mode '{name}': 'intervals' must start with 0")
    if intervals != sorted(intervals):
        raise ValueError(f"Mode '{name}': 'intervals' must be sorted ascending")
    if len(set(intervals)) != len(intervals):
        raise ValueError(f"Mode '{name}': 'intervals' must not contain duplicates")
    if any(x < 0 or x > 11 for x in intervals):
        raise ValueError(f"Mode '{name}': 'intervals' values must be between 0 and 11")

    # characteristic
    characteristic = mode.get("characteristic")
    if not isinstance(characteristic, list) or len(characteristic) == 0:
        raise ValueError(f"Mode '{name}': 'characteristic' must be a non-empty list")
    if not all(isinstance(x, int) for x in characteristic):
        raise ValueError(f"Mode '{name}': 'characteristic' must contain integers")
    if 0 in characteristic:
        raise ValueError(f"Mode '{name}': 'characteristic' must not contain 0")
    if not set(characteristic).issubset(set(intervals)):
        raise ValueError(f"Mode '{name}': 'characteristic' must be a subset of 'intervals'")

    # boost
    boost = mode.get("boost")
    if not isinstance(boost, (int, float)):
        raise ValueError(f"Mode '{name}': 'boost' must be a number")
    if boost <= 0:
        raise ValueError(f"Mode '{name}': 'boost' must be greater than 0")

    # stay_on_characteristic
    stay_on_char = mode.get("stay_on_characteristic")
    if not isinstance(stay_on_char, (int, float)):
        raise ValueError(f"Mode '{name}': 'stay_on_characteristic' must be a number")
    if stay_on_char <= 0:
        raise ValueError(f"Mode '{name}': 'stay_on_characteristic' must be greater than 0")

    # return_to_root
    return_to_root = mode.get("return_to_root")
    if not isinstance(return_to_root, (int, float)):
        raise ValueError(f"Mode '{name}': 'return_to_root' must be a number")
    if return_to_root <= 0:
        raise ValueError(f"Mode '{name}': 'return_to_root' must be greater than 0")

    # cadence_degrees (optional): scale degrees that lead back to the root
    # as a cadence approach (e.g. b2 in Phrygian, leading tone in harmonic minor).
    # Default: [1] – the second degree.
    cadence_degrees = mode.get("cadence_degrees", [1])
    if not isinstance(cadence_degrees, list) or len(cadence_degrees) == 0:
        raise ValueError(f"Mode '{name}': 'cadence_degrees' must be a non-empty list")
    if not all(isinstance(x, int) for x in cadence_degrees):
        raise ValueError(f"Mode '{name}': 'cadence_degrees' must contain integers")
    if any(x < 0 or x > 6 for x in cadence_degrees):
        raise ValueError(f"Mode '{name}': 'cadence_degrees' values must be between 0 and 6")

    return {
        "intervals": intervals,
        "characteristic": characteristic,
        "boost": boost,
        "stay_on_characteristic": stay_on_char,
        "return_to_root": return_to_root,
        "cadence_degrees": cadence_degrees,
    }


def load_mode(name: str):
    data = _load_modes_data()
    if name not in data:
        raise KeyError(f"Unknown mode: {name}")
    return _validate_mode(name, data[name])


def load_all_modes():
    data = _load_modes_data()
    result = {}
    for name, mode in data.items():
        result[name] = _validate_mode(name, mode)
    return result
