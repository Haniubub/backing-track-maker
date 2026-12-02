import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.riff import generate_riff, _build_weights
from src.theory import MODES, RANGES, note_name_to_midi, clamp_to_range
from src.model import NoteEvent
from src.modes import load_mode

def test_same_seed_same_events():
    genre = _load_genre("metal_mid")
    ev1 = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    ev2 = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    assert ev1 == ev2


def test_guitar_mode_riff_neutral():
    # guitar_mode: riff (oder fehlend) -> bitgleich zum heutigen Stand.
    # Schritt 1 aendert kein Verhalten; der Neutral-Test sichert das ab.
    genre = _load_genre("metal_mid")
    a = generate_riff("phrygian_dominant", "A", 16, dict(genre), set(), "guitar", 42)
    genre["guitar_mode"] = "riff"
    b = generate_riff("phrygian_dominant", "A", 16, dict(genre), set(), "guitar", 42)
    assert [(e.start, e.pitch, e.velocity) for e in a] ==            [(e.start, e.pitch, e.velocity) for e in b]

def test_pitch_classes_in_scale():
    genre = _load_genre("metal_mid")
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    root_pc = 9  # A
    scale = set(MODES["phrygian_dominant"])
    for ev in events:
        assert (ev.pitch - root_pc) % 12 in scale

def test_pitches_in_range():
    genre = _load_genre("metal_mid")
    for instrument in ("bass", "guitar", "keys"):
        events = generate_riff("phrygian_dominant", "A", 16, genre, set(), instrument, 42)
        low, high = RANGES[instrument]
        for ev in events:
            assert low <= ev.pitch <= high

def test_total_length():
    genre = _load_genre("metal_mid")
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    total_ticks = 16 * 4 * 480
    max_end = max(ev.start + ev.duration for ev in events)
    assert max_end <= total_ticks

def test_no_overlap_same_pitch():
    genre = _load_genre("metal_mid")
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    events_sorted = sorted(events, key=lambda e: e.start)
    for i in range(len(events_sorted)-1):
        if events_sorted[i].pitch == events_sorted[i+1].pitch:
            assert events_sorted[i].start + events_sorted[i].duration <= events_sorted[i+1].start

def test_empty_kick_beats_ok():
    genre = _load_genre("metal_mid")
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    assert len(events) > 0

def test_powerchord_interval_is_fifth():
    genre = _load_genre("metal_mid")
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    from collections import defaultdict
    groups = defaultdict(list)
    for ev in events:
        groups[ev.start].append(ev.pitch)
    for start, pitches in groups.items():
        if len(pitches) > 1:
            diff = max(pitches) - min(pitches)
            assert diff == 7, f"At start {start}, pitches {pitches} diff {diff}"

def test_vocabulary_includes_characteristic():
    genre = _load_genre("metal_mid")
    genre["vocabulary_size"] = 1
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    root_pc = 9  # A
    mode_data = load_mode("phrygian_dominant")
    characteristic = mode_data["characteristic"]
    characteristic_pcs = { (root_pc + interval) % 12 for interval in characteristic }
    pitch_classes = { (ev.pitch - root_pc) % 12 for ev in events }
    assert pitch_classes & characteristic_pcs, "No characteristic pitch class found"

def test_characteristic_is_transient():
    genre = _load_genre("metal_mid")
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    root_pc = 9  # A
    mode_data = load_mode("phrygian_dominant")
    characteristic = mode_data["characteristic"]
    characteristic_pcs = { (root_pc + interval) % 12 for interval in characteristic }
    events_sorted = sorted(events, key=lambda e: e.start)
    max_run = 0
    cur_run = 0
    for ev in events_sorted:
        if (ev.pitch - root_pc) % 12 in characteristic_pcs:
            cur_run += 1
            if cur_run > max_run:
                max_run = cur_run
        else:
            cur_run = 0
    total = len(events)
    assert max_run <= total // 3, f"Longest characteristic run {max_run} exceeds one third of total {total}"

def test_no_tritone_leaps_in_weights():
    # Für jede Skala: kein Übergang zwischen Tönen mit 6 Halbtönen Abstand darf Gewicht haben
    root = note_name_to_midi("A")
    for mode_name, intervals in MODES.items():
        states = [root + i for i in intervals]
        mode_data = load_mode(mode_name)
        char_pitches = [root + i for i in mode_data["characteristic"]]
        weights = _build_weights(states, root, char_pitches,
                                 stay_w=60, step_w=20, leap_w=5,
                                 stay_on_char=0.25, boost=3.0, return_to_root=2.0)
        for (frm, to), w in weights.items():
            if frm != to and abs(frm - to) == 6:
                assert w == 0.0, f"Tritone leap allowed in {mode_name}: {frm}->{to}"

def test_riff_has_no_tritone_leaps():
    genre = _load_genre("metal_mid")
    genre["powerchord_prob"] = 0.0
    genre["root_on_downbeat"] = False
    genre["vocabulary_size"] = 7  # alle Skalenstufen, damit Sprünge möglich wären
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    # Grundton pro Startzeit = Melodiestimme (Powerchords sind aus)
    groups = {}
    for ev in events:
        groups[ev.start] = ev.pitch
    pitches = [groups[s] for s in sorted(groups)]
    for i in range(len(pitches) - 1):
        assert abs(pitches[i + 1] - pitches[i]) != 6, f"Tritone leap in riff: {pitches[i]}->{pitches[i+1]}"

def test_cadence_ends_phrase_on_lead_or_root():
    genre = _load_genre("metal_mid")
    genre["cadence_boost"] = 1e6
    genre["powerchord_prob"] = 0.0
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    root = note_name_to_midi("A")
    scale = MODES["phrygian_dominant"]
    cadence_lead = root + scale[1]  # b2 für phrygian_dominant
    # Events werden über root_range gefaltet – Erwartung entsprechend clampsen
    low, high = genre["root_range"]
    expected = {clamp_to_range([cadence_lead], low, high)[0],
                clamp_to_range([root], low, high)[0]}
    jitter = genre["timing_jitter_ticks"]
    # Kadenz-Beat: letzter Schlag jeder 2-Takt-Phrase (Takt 2,4,...,16, Schlag 3)
    for phrase_end_bar in range(1, 16, 2):
        beat_start = phrase_end_bar * 4 * 480 + 3 * 480
        # nur der Kadenz-Beat selbst (nicht der Folge-Beat der nächsten Phrase)
        tones = {ev.pitch for ev in events
                 if beat_start - jitter <= ev.start < beat_start + 480}
        assert len(tones) == 1, f"Cadence beat {phrase_end_bar} has tones {tones}"
        ton = next(iter(tones))
        assert ton in expected, f"Cadence beat {phrase_end_bar}: pitch {ton} (expected {expected})"


def test_riff_prefers_chord_tones():
    genre = _load_genre("metal_mid")
    genre["progression"] = [0, 1]
    genre["chord_boost"] = 100.0
    genre["powerchord_prob"] = 0.0
    genre["root_on_downbeat"] = False
    genre["vocabulary_size"] = 7
    events = generate_riff("phrygian_dominant", "A", 16, genre, set(), "guitar", 42)
    root = note_name_to_midi("A")
    scale = MODES["phrygian_dominant"]
    # Grundton pro Schlag bestimmen
    beat_tones = {}
    for ev in events:
        beat = ev.start // 480
        if beat not in beat_tones:
            beat_tones[beat] = ev.pitch
    low, high = genre["root_range"]
    total = 0
    chord_hits = 0
    for beat, pitch in beat_tones.items():
        degree = genre["progression"][(beat // 4) % len(genre["progression"])]
        chord = set(clamp_to_range([root + scale[(degree + k) % len(scale)]], low, high)[0]
                    for k in (0, 2, 4))
        total += 1
        if pitch in chord:
            chord_hits += 1
    assert chord_hits / total > 0.6, f"Only {chord_hits}/{total} beats on chord tones"


def test_coupling_zero_is_neutral():
    # pitch_accent_coupling=0.0 muss bitgleiche Events liefern wie das
    # fehlende Feld (Default 0.0 = entkoppelt). Fängt stille Regressionen.
    genre = _load_genre("metal_mid")
    with_c = dict(genre)
    with_c["pitch_accent_coupling"] = 0.0
    without_c = dict(genre)
    without_c.pop("pitch_accent_coupling", None)
    ev1 = generate_riff("phrygian_dominant", "A", 16, with_c, set(), "guitar", 42)
    ev2 = generate_riff("phrygian_dominant", "A", 16, without_c, set(), "guitar", 42)
    assert ev1 == ev2


def test_contour_bias_zero_is_neutral():
    # contour_bias=0.0 muss bitgleiche Events liefern wie das fehlende Feld
    # (Default 0.0 = kein Kontur-Effekt). Fängt stille Regressionen.
    genre = _load_genre("metal_mid")
    with_b = dict(genre)
    with_b["contour_bias"] = 0.0
    without_b = dict(genre)
    without_b.pop("contour_bias", None)
    ev1 = generate_riff("phrygian_dominant", "A", 16, with_b, set(), "guitar", 42)
    ev2 = generate_riff("phrygian_dominant", "A", 16, without_b, set(), "guitar", 42)
    assert ev1 == ev2


def test_beat_velocity_accents_downbeats():
    genre = _load_genre("metal_mid")
    genre["beat_velocity"] = [1.0, 0.6, 1.0, 0.6]
    genre["velocity_jitter"] = 0
    genre["timing_jitter_ticks"] = 0
    genre["cells_on_kick"] = {"downpm": 100}
    genre["cells_off_kick"] = {"downpm": 100}
    genre["cells_on_snare"] = {"downpm": 100}
    events = generate_riff("phrygian_dominant", "A", 8, genre, set(), "guitar", 42)
    sums = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0}
    counts = {0: 0, 1: 0, 2: 0, 3: 0}
    for ev in events:
        beat = (ev.start // 480) % 4
        sums[beat] += ev.velocity
        counts[beat] += 1
    avg = {b: sums[b] / counts[b] for b in sums if counts[b]}
    assert counts[0] > 0 and counts[1] > 0
    assert avg[0] > avg[1], f"Downbeat not accented: {avg}"
    assert avg[2] > avg[1]


def test_snare_backbeat_has_guitar():
    genre = _load_genre("metal_mid")
    genre["cells_on_snare"] = {"downpm": 100}
    snares = {1, 3, 5, 7, 9, 11, 13, 15}  # Schlag 2 und 4, 8 Takte
    events = generate_riff("phrygian_dominant", "A", 8, genre, set(), "guitar", 42, snare_beats=snares)
    jitter = genre["timing_jitter_ticks"]
    for beat in snares:
        ok = any(abs(ev.start - beat * 480) <= jitter for ev in events)
        assert ok, f"No guitar event on snare beat {beat}"


def test_note_length_neutral():
    # Phase-1-Mechanik neutral: Ohne Haltenoten in den Gewichten ist die
    # Anschlaglaenge durch note_len_ratio (<= 1.0) gedeckelt - kein Event
    # laenger als ein Schlag. Eine Zelle mit expliziter Laenge (hold2/hold4)
    # wird nur gewaehlt, wenn ein Genre sie gewichtet; solange das kein Genre
    # tut, bleibt der Sound bitgleich (Neutralitaets-Test).
    import yaml
    cfg = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                       "config", "test_cases.yaml")
    with open(cfg, "r", encoding="utf-8") as f:
        cases = yaml.safe_load(f)
    for c in cases:
        genre = _load_genre(c["genre"])
        weights = (genre.get("cells_on_kick", {})
                   | genre.get("cells_off_kick", {})
                   | genre.get("cells_on_snare", {}))
        if any(k.startswith("hold") for k in weights):
            continue  # Genre nutzt lange Laengen -> nicht im Neutral-Test
        events = generate_riff(c.get("mode", "phrygian_dominant"), c["root"],
                               8, genre, set(), "guitar", c.get("seed", 42))
        over = [e for e in events if e.duration > 480]
        assert not over, f"{c['genre']}: {len(over)} Events laenger als ein Schlag"


def _load_genre(name):
    from src.genres import load_genre
    return load_genre(name)


def test_snap_quality_bars_arithmetic():
    # Regression Snap-Arithmetik: Gleichstand-abwaerts, naechster Akkordton.
    from src.riff import _snap_quality_bars
    from src.theory import MODES, note_name_to_midi
    from src.model import NoteEvent
    scale = MODES["mixolydian"]
    root = note_name_to_midi("A")  # 69
    quals = {3: "dom7", 4: "dom7"}
    tpb = 480
    prog = [0, 0, 0, 0, 3, 3, 0, 0, 4, 0]

    # E7-Takt (degree 4 = Takt 8): G (pc 7) -> G# (8), A (pc 9) -> G# (8)
    evs = _snap_quality_bars(
        [NoteEvent(start=8*4*tpb, duration=100, pitch=55, velocity=100),
         NoteEvent(start=8*4*tpb, duration=100, pitch=57, velocity=100)],
        prog, scale, root, quals, tpb)
    assert sorted(e.pitch % 12 for e in evs) == [8, 8]

    # D7-Takt (degree 3 = Takt 4): C# (pc 1) -> C (0, Gleichstand abwaerts);
    # E (pc 4) -> D (2, Gleichstand abwaerts statt 6 aufwaerts)
    evs2 = _snap_quality_bars(
        [NoteEvent(start=4*4*tpb, duration=100, pitch=49, velocity=100),   # pc 1
         NoteEvent(start=4*4*tpb, duration=100, pitch=52, velocity=100)],  # pc 4
        prog, scale, root, quals, tpb)
    assert sorted(e.pitch % 12 for e in evs2) == [0, 2]

    # Nicht-Qualitaets-Takt (degree 0 = Takt 0) bleibt unveraendert
    keep = _snap_quality_bars(
        [NoteEvent(start=0, duration=100, pitch=69, velocity=100)],
        prog, scale, root, quals, tpb)
    assert keep[0].pitch == 69
