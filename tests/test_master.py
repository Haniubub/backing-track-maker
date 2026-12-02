import sys
import os
import subprocess

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.master import master_track, analyze_loudness


def _make_test_wav(path):
    # 3 Sekunden leiser Sinus (500 Hz, -20 dB)
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i",
         "sine=frequency=500:duration=3",
         "-af", "volume=-20dB", "-ar", "44100", "-ac", "2", path],
        check=True, capture_output=True,
    )


def test_master_track_reaches_minus_14_lufs():
    src = "/tmp/btm_master_test.wav"
    _make_test_wav(src)
    before = analyze_loudness(src)["input_i"]
    assert before < -14.0, f"Test tone should be quieter than -14, got {before}"
    master_track(src, target_lufs=-14.0)
    after = analyze_loudness(src)["input_i"]
    assert abs(after - (-14.0)) < 0.5, f"Integrated loudness {after}, expected ~-14"


def test_master_track_reduces_loud_tone():
    src = "/tmp/btm_master_loud.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i",
         "sine=frequency=500:duration=3",
         "-af", "volume=-6dB", "-ar", "44100", "-ac", "2", src],
        check=True, capture_output=True,
    )
    master_track(src, target_lufs=-14.0)
    after = analyze_loudness(src)["input_i"]
    assert abs(after - (-14.0)) < 0.5, f"Integrated loudness {after}, expected ~-14"
