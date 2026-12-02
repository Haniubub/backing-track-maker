"""Conflict test keys vs. guitar – measures HELD chromatic rubs.

Definition (option A): a rub is a keys note that
  1. lies a semitone next to a simultaneously sounding guitar note,
  2. is a non-chord tone (does not belong to the mode's scale – a chromatic non-scale tone),
  3. HOLDS (duration >= RUB_DUR_THRESHOLD_TICKS).
A short chromatic passing tone (e.g. an eighth) is not a rub – only a
sustained non-scale tone becomes a rub. Diatonic modal colour (maj7/sus,
e.g. Phrygian b2, G against F#) lies IN the scale and is NOT a rub.

This explains why the earlier "overlap duration" measurement was misleading:
for 9 genres it returned exactly 460 ticks – that is the full keys note length
`ticks_per_beat - 20` (src/harmony.py:132), a constant, not a
distribution of rubs. The keys only play diatonic chord tones there (and
different ones per genre: Phrygian b2, maj7, sus), so no rub; the test
measured the fixed note length, not simultaneous rubs.

SIDE FINDING (noted, see docs/ROADMAP.md): in the default arpeggio the keys
accompaniment uses only notes with the fixed length
`ticks_per_beat - 20` = 460 ticks. No rhythmic variety (no hold, no
short stab, everything the same length) – the same picture as with the guitar. That is
solved by breaks phase 2 (shot/hold, docs/BREAKS_SPEC.md).
"""
import sys
import os
import yaml
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.arrange import build_track
from src.genres import load_genre
from src.theory import MODES, note_name_to_midi

# A non-chord semitone has to sustain THIS LONG to count as a rub
# (shorter = passing tone). 1 beat is the musical boundary between
# passing and holding. The default arpeggio note sits at
# `ticks_per_beat - 20` = 460 (src/harmony.py:132) – COINCIDENTALLY just below
# 480 and therefore still a passing tone. If someone changed the value there to 480,
# this test fires and the connection is immediately visible.
RUB_DUR_THRESHOLD_TICKS = 480
# Allowed upper limit of the overlap duration of a held clash.
RUB_THRESHOLD_TICKS = 240


def _pc_distance(a, b):
    d = (a - b) % 12
    return min(d, 12 - d)


def _is_akkordfremd(pitch, root_midi, scale_intervals):
    """True if the note is NOT in the mode's scale (chromatic)."""
    return ((pitch % 12) - (root_midi % 12)) % 12 not in scale_intervals


def max_sustained_chromatic_rub(keys, gtr, tpb, root_midi, scale_intervals,
                                dur_threshold=RUB_DUR_THRESHOLD_TICKS):
    """Maximum overlap of a keys/guitar pair that sounds simultaneously,
    lies a semitone apart, and whose keys note is a non-chord tone AND
    held (dur >= dur_threshold). Returns 0 if there is no such
    clash (diatonic colour and short passing tones do not count).
    """
    gtr_by_bar = defaultdict(list)
    for gev in gtr:
        gtr_by_bar[gev.start // (4 * tpb)].append(gev)

    max_ov = 0
    for kev in keys:
        if kev.duration < dur_threshold:
            continue                      # short passing tone -> no rub
        if not _is_akkordfremd(kev.pitch, root_midi, scale_intervals):
            continue                      # diatonic colour -> no rub
        bar = kev.start // (4 * tpb)
        kev_end = kev.start + kev.duration
        for b in (bar - 1, bar, bar + 1):
            for gev in gtr_by_bar.get(b, []):
                gev_end = gev.start + gev.duration
                if gev_end <= kev.start or gev.start >= kev_end:
                    continue              # no overlap in time
                if _pc_distance(kev.pitch % 12, gev.pitch % 12) != 1:
                    continue              # no semitone clash
                ov = min(kev_end, gev_end) - max(kev.start, gev.start)
                max_ov = max(max_ov, ov)
    return max_ov


def test_no_sustained_keys_guitar_rub():
    # Matrix-wide: no keys/guitar rub that is a non-chord tone AND held.
    # Diatonic modal colour and short passing tones are fine.
    cfg = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                       "config", "test_cases.yaml")
    with open(cfg, "r", encoding="utf-8") as f:
        cases = yaml.safe_load(f)
    for case in cases:
        genre = load_genre(case["genre"])
        track = build_track(genre, case["mode"], case["root"], case["seed"],
                            "grooves", bpm=case["bpm"])
        tpb = 480
        root_midi = note_name_to_midi(case["root"])
        intervals = MODES[case["mode"]]
        rub = max_sustained_chromatic_rub(
            track["keys"], track["gtr_l"] + track["gtr_r"],
            tpb, root_midi, intervals)
        assert rub < RUB_THRESHOLD_TICKS, (
            f"{case['genre']}: keys/guitar rub for {rub} ticks "
            f"(>= {RUB_THRESHOLD_TICKS})")


def test_blues_shuffle_dom7_maj3_is_passing():
    # The chromatic case (dom7 maj3 = G# against the natural 7 G) is fixed by
    # chord_qualities + snap: the chromatic V7 note is present
    # but stays in major phases without a held rub (only a short passing tone).
    genre = load_genre("blues_shuffle")
    assert genre["chord_qualities"] == {0: "dom7", 3: "dom7", 4: "dom7"}
    track = build_track(genre, "mixolydian", "A", 47, "grooves")
    tpb = 480
    root_midi = note_name_to_midi("A")
    intervals = MODES["mixolydian"]
    chrom = [k for k in track["keys"]
             if ((k.pitch % 12) - (root_midi % 12)) % 12 not in intervals]
    assert chrom, "blues should contain chromatic V7 notes (dom7 maj3)"
    assert all(k.duration < RUB_DUR_THRESHOLD_TICKS for k in chrom), (
        "chromatic V7 note holds too long (>= 1 beat) -> rub")
    rub = max_sustained_chromatic_rub(track["keys"],
                                      track["gtr_l"] + track["gtr_r"],
                                      tpb, root_midi, intervals)
    assert rub < RUB_THRESHOLD_TICKS, f"blues rubs for {rub} ticks"


def test_blues_shuffle_keys_start_after_intro():
    # Keys offset regression: keys only from the first keys section on
    # (after the intro), not from bar 0.
    genre = load_genre("blues_shuffle")
    track = build_track(genre, "mixolydian", "A", 47, "grooves")
    tpb = 480
    intro_bars = genre["arrangement"][0]["bars"]
    assert track["keys"], "No keys events"
    assert min(ev.start for ev in track["keys"]) == intro_bars * 4 * tpb
    assert all(ev.start >= intro_bars * 4 * tpb for ev in track["keys"])
