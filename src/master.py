"""Loudness-Mastering: normalisiert WAV-Dateien auf einen LUFS-Zielwert.

Nutzt ffmpeg loudnorm im Two-Pass-Verfahren (messen, dann linear anwenden),
damit der Integrated Loudness exakt auf dem Zielwert liegt, ohne die
Dynamik zu verändern (kein Kompressor).
"""
import json
import os
import subprocess


def _run(cmd):
    completed = subprocess.run(cmd, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {completed.stderr[-500:]}")
    return completed


def analyze_loudness(wav_path: str) -> dict:
    """Erster Pass: misst Integrated Loudness, True Peak, LRA, Threshold."""
    cmd = [
        "ffmpeg", "-i", wav_path,
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json",
        "-f", "null", "-",
    ]
    completed = _run(cmd)
    lines = completed.stderr.splitlines()
    try:
        start = next(i for i, l in enumerate(lines) if l.strip().startswith("{"))
        end = next(i for i, l in enumerate(lines) if l.strip() == "}")
        data = json.loads("\n".join(lines[start:end + 1]))
    except (StopIteration, json.JSONDecodeError) as e:
        raise RuntimeError(f"Could not parse loudnorm measurement: {e}")
    # ffmpeg liefert Strings – für die Verarbeitung in Floats wandeln
    for key in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset"):
        data[key] = float(data[key])
    return data


def normalize_loudness(wav_path: str, out_path: str,
                       target_lufs: float = -14.0,
                       true_peak: float = -1.0) -> str:
    """Zweiter Pass: linearer Gain, damit die Datei exakt auf target_lufs liegt."""
    measured = analyze_loudness(wav_path)
    filter_str = (
        f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11"
        f":measured_I={measured['input_i']}"
        f":measured_TP={measured['input_tp']}"
        f":measured_LRA={measured['input_lra']}"
        f":measured_thresh={measured['input_thresh']}"
        f":offset={measured['target_offset']}"
        f":linear=true"
    )
    tmp = out_path + ".tmp.wav"
    cmd = ["ffmpeg", "-y", "-i", wav_path, "-af", filter_str, "-ar", "44100", tmp]
    _run(cmd)
    os.replace(tmp, out_path)
    return out_path


def master_track(wav_path: str, target_lufs: float = -14.0) -> str:
    """In-Place-Mastering einer gerenderten WAV."""
    return normalize_loudness(wav_path, wav_path, target_lufs)
