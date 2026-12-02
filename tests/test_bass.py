import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.riff import generate_riff
from src.genres import load_genre
from src.bass import derive_bass

def _get_genre():
    return load_genre("metal_mid")

def _get_gtr_events():
    genre = _get_genre()
    return generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)

def test_bass_pitches_in_range():
    genre = _get_genre()
    gtr = _get_gtr_events()
    bass_low, bass_high = genre["bass_range"]
    bass = derive_bass(gtr, bass_low, bass_high, follow=genre["bass_follow"],
                       velocity_scale=genre["bass_velocity_scale"], ticks_per_beat=480)
    for ev in bass:
        assert bass_low <= ev.pitch <= bass_high

def test_bass_pitch_classes_in_guitar():
    genre = _get_genre()
    gtr = _get_gtr_events()
    bass_low, bass_high = genre["bass_range"]
    bass = derive_bass(gtr, bass_low, bass_high, follow=genre["bass_follow"],
                       velocity_scale=genre["bass_velocity_scale"], ticks_per_beat=480)
    gtr_pcs = {ev.pitch % 12 for ev in gtr}
    for ev in bass:
        assert (ev.pitch % 12) in gtr_pcs

def test_exact_count_matches_guitar_starts():
    genre = _get_genre()
    gtr = _get_gtr_events()
    bass_low, bass_high = genre["bass_range"]
    bass = derive_bass(gtr, bass_low, bass_high, follow="exact",
                       velocity_scale=genre["bass_velocity_scale"], ticks_per_beat=480)
    distinct_starts = {ev.start for ev in gtr}
    assert len(bass) == len(distinct_starts)

def test_beat_follow_max_one_per_beat():
    genre = _get_genre()
    gtr = _get_gtr_events()
    bass_low, bass_high = genre["bass_range"]
    bass = derive_bass(gtr, bass_low, bass_high, follow="beat",
                       velocity_scale=genre["bass_velocity_scale"], ticks_per_beat=480)
    from collections import Counter
    beat_counts = Counter(ev.start // 480 for ev in bass)
    for beat, cnt in beat_counts.items():
        assert cnt <= 1
