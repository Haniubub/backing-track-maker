"""Render smoke test: calls REAPER and checks that the WAV contains sound.

Only runs when REAPER is available (REAPER_PATH set or 'reaper' on the
PATH). That way a regression in the render call shows up instead of going
unnoticed – the pure logic tests do not cover REAPER.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest

from src import genres, arrange, midi_out, render


def _reaper_available() -> bool:
    env = os.environ.get("REAPER_PATH")
    if env:
        return True
    return shutil.which("reaper") is not None


pytestmark = [
    pytest.mark.smoke,
    pytest.mark.skipif(
        not _reaper_available(),
        reason="REAPER not available (REAPER_PATH not set / reaper not on PATH)",
    ),
]


def _mean_volume_db(wav_path: str):
    out = subprocess.run(
        ["ffmpeg", "-i", wav_path, "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    for line in out.stderr.splitlines():
        if "mean_volume" in line:
            # Format: "[Parsed_volumedetect_0 ...] mean_volume: -12.3 dB"
            return float(line.split("mean_volume:")[1].strip().split(" ")[0])
    return None


def test_render_produces_audible_audio():
    """A 4-bar track must be rendered as a non-silent WAV."""
    genre = genres.load_genre("metal_mid")
    genre["arrangement"] = [
        {"name": "main", "bars": 4,
         "instruments": ["drums", "bass", "keys", "guitar"],
         "groove": "own_metal_8", "progression": [0]},
    ]
    track = arrange.build_track(genre, "phrygian_dominant", "A", 42, "grooves")
    track_id = "smoke_test"
    midi_out.write_track_files(track_id, track["groove_segments"], track["bass"],
                               track["gtr_l"], track["gtr_r"], track["keys"], 140)

    wav = render.render(track_id, 140, total_bars=track["total_bars"])
    try:
        mean = _mean_volume_db(wav)
        assert mean is not None, "volumedetect lieferte keinen mean_volume-Wert"
        assert mean > -60.0, f"WAV seems silent (mean_volume={mean} dB)"
    finally:
        if os.path.isfile(wav):
            os.remove(wav)
