import sys
import os
import random
import mido

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest

from src.arrange import load_arrangement, build_track
from src.genres import load_genre
from src.midi_out import _write_groove_segments


def _genre_with_arrangement():
    genre = load_genre("metal_mid")
    genre["ring_out_bars"] = 0  # dieser Test prueft die Section-Logik, nicht den Ausklang
    genre["arrangement"] = [
        {"name": "intro", "bars": 4, "instruments": ["drums", "bass"],
         "groove": "own_ride.mid", "progression": [0]},
        {"name": "verse", "bars": 8, "instruments": ["drums", "bass", "keys", "guitar"],
         "groove": "own_metal_8.mid", "progression": [0, 1]},
    ]
    return genre


def test_load_arrangement_rejects_negative_bars():
    genre = _genre_with_arrangement()
    genre["arrangement"][0]["bars"] = -1
    with pytest.raises(ValueError):
        load_arrangement(genre)


def test_load_arrangement_rejects_unknown_instrument():
    genre = _genre_with_arrangement()
    genre["arrangement"][0]["instruments"] = ["violin"]
    with pytest.raises(ValueError):
        load_arrangement(genre)


def test_build_track_respects_section_instruments():
    genre = _genre_with_arrangement()
    track = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    tpb = 480
    intro_ticks = 4 * 4 * tpb
    total_ticks = 12 * 4 * tpb
    # Gitarre: nur im Verse (ab Takt 4), nichts im Intro
    for ev in track["gtr_l"]:
        assert ev.start >= intro_ticks
        assert ev.start + ev.duration <= total_ticks
    assert len(track["gtr_l"]) > 0
    # Keys: nur Verse (8 Takte -> 32 Viertel)
    assert len(track["keys"]) == 8 * 4
    # Keys erst ab dem Verse (Offset-Bug-Regression: nie im Intro)
    assert min(ev.start for ev in track["keys"]) == intro_ticks
    assert all(ev.start >= intro_ticks for ev in track["keys"])
    # Groove-Segmente korrekt
    assert track["groove_segments"] == [
        ("grooves/own_ride.mid", 4),
        ("grooves/own_metal_8.mid", 8),
    ]
    assert track["total_bars"] == 12


def test_build_track_deterministic():
    genre = _genre_with_arrangement()
    t1 = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    t2 = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    assert t1["gtr_l"] == t2["gtr_l"]
    assert t1["bass"] == t2["bass"]


def test_all_genres_reach_target_length():
    import yaml
    with open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "test_cases.yaml")) as f:
        cases = yaml.safe_load(f)
    for case in cases:
        from src.genres import load_genre
        genre = load_genre(case["genre"])
        track = build_track(genre, case.get("mode", "phrygian_dominant"),
                            case["root"], case.get("seed", 42), "grooves")
        secs = track["total_bars"] * 4 * 60 / case["bpm"]
        assert secs >= 165, f"{case['genre']} reaches only {secs:.0f}s (< 2:45)"


def test_full_midi_pipeline_consistency(tmp_path):
    from src.midi_out import write_track_files
    genre = load_genre("metal_mid")
    genre["ring_out_bars"] = 0  # Basis-Pipeline ohne Ausklang pruefen
    track = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    write_track_files("itest", track["groove_segments"], track["bass"],
                      track["gtr_l"], track["gtr_r"], track["keys"], 140,
                      seed=42, build_dir=str(tmp_path))
    tpb = 480
    total_ticks = track["total_bars"] * 4 * tpb

    # Jede Spur: existiert, hat Noten, ragt nicht über die Länge hinaus
    # (fängt z.B. den write_events-Drift, der Noten nach hinten verschiebt)
    for name in ("drums.mid", "bass.mid", "keys.mid", "gtr_l.mid", "gtr_r.mid"):
        p = tmp_path / name
        assert p.exists(), f"{name} fehlt"
        mid = mido.MidiFile(str(p))
        notes = 0
        max_t = 0
        for tr in mid.tracks:
            t = 0
            for m in tr:
                t += m.time
                if m.type == 'note_on' and m.velocity > 0:
                    notes += 1
                if not m.is_meta:
                    max_t = max(max_t, t)
        assert notes > 0, f"{name} ist leer"
        assert max_t <= total_ticks + tpb,             f"{name} ragt über die Länge hinaus: {max_t} > {total_ticks}"

    # Keys: exakt eine Viertelnote pro Schlag (Harmonie-Begleitung)
    keys_expected = sum(s.bars for s in track["sections"]
                        if "keys" in s.instruments) * 4
    keys_mid = mido.MidiFile(str(tmp_path / "keys.mid"))
    keys_count = sum(1 for tr in keys_mid.tracks for m in tr
                     if m.type == 'note_on' and m.velocity > 0)
    assert keys_count == keys_expected, f"Keys: {keys_count} statt {keys_expected}"

    # Gitarren-Doppelspur: gleicher Riff, gleiche Events (Stereobreite via 15-Tick-Versatz)
    assert len(track["gtr_l"]) == len(track["gtr_r"])
    for a, b in zip(track["gtr_l"], track["gtr_r"]):
        assert a.pitch == b.pitch and a.duration == b.duration and a.velocity == b.velocity

    # Bass folgt der Gitarre (gleiche Tonhöhenklassen)
    gtr_pcs = {ev.pitch % 12 for ev in track["gtr_l"]}
    for ev in track["bass"]:
        assert ev.pitch % 12 in gtr_pcs,             f"Bass-Tonhöhenklasse {ev.pitch % 12} nicht in Gitarre"


def test_matrix_all_genres_build():
    import glob
    from src.genres import load_genre
    for path in glob.glob(os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "genres", "*.yaml")):
        name = os.path.splitext(os.path.basename(path))[0]
        genre = load_genre(name)
        track = build_track(genre, "phrygian_dominant", "A", 1, "grooves")
        assert track["total_bars"] > 0
        assert len(track["gtr_l"]) > 0
        assert len(track["bass"]) > 0


def test_write_events_no_drift_with_powerchords():
    from src.midi_out import write_events
    from src.model import NoteEvent
    events = [
        NoteEvent(start=0, duration=100, pitch=57, velocity=100),
        NoteEvent(start=0, duration=100, pitch=64, velocity=100),   # Powerchord
        NoteEvent(start=480, duration=100, pitch=57, velocity=100),
        NoteEvent(start=480, duration=100, pitch=64, velocity=100),
    ]
    path = "/tmp/btm_drift_test.mid"
    write_events(path, events, 3, 140)
    mid = mido.MidiFile(path)
    ons = []
    offs = []
    for tr in mid.tracks:
        t = 0
        for m in tr:
            t += m.time
            if m.type == "note_on" and m.velocity > 0:
                ons.append(t)
            if m.type == "note_off":
                offs.append(t)
    # Alle note_on exakt bei 0 oder 480 – keine Drift
    assert set(ons) == {0, 480}, f"Drift: note_on at {sorted(ons)}"
    # note_off bei 100/580
    assert set(offs) == {100, 580}, f"note_off at {sorted(offs)}"


def test_bass_plays_in_sections_without_guitar():
    genre = _genre_with_arrangement()
    genre["arrangement"][0]["instruments"] = ["drums", "bass"]  # intro ohne Gitarre
    track = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    tpb = 480
    # Im Intro (Takte 0-3) muss der Bass spielen
    intro_bass = [ev for ev in track["bass"] if ev.start < 4 * 4 * tpb]
    assert len(intro_bass) > 0, "No bass in section without guitar"
    # Gitarren spielen erst ab dem Verse
    assert all(ev.start >= 4 * 4 * tpb for ev in track["gtr_l"])


def test_fill_events_eight_sixteenths_rising_velocity():
    from src.groove_builder import fill_events
    evs = fill_events(random.Random(42))
    assert len(evs) == 8
    starts = [s for s, *_ in evs]
    vels = [v for _, _, v, _ in evs]
    # Roll ueber Beat 2.0 .. 3.75
    assert starts[0] == 2 * 480
    assert starts[-1] == int(round(3.75 * 480))
    # Velocity ansteigend 90 -> 120
    assert vels == sorted(vels), f"Velocity steigt nicht: {vels}"
    assert vels[0] == 90 and vels[-1] == 120
    # nur Toms/Snare
    assert all(n in (41, 45, 48, 38) for _, n, _, _ in evs)


def test_fill_keeps_groove_beats01_and_no_double_crash():
    from src.midi_out import _build_groove_events
    segments = [("grooves/own_metal_8.mid", 8), ("grooves/own_metal_8.mid", 4)]
    events, tpb = _build_groove_events(segments, rng=random.Random(42),
                                       fill={"every": None, "at_section_end": True})
    bar = 4 * tpb
    fill_start = 7 * bar  # letzter Takt des ersten Segments
    groove_01, roll_23 = [], []
    for t, m in events:
        if m.type != 'note_on' or m.velocity <= 0:
            continue
        if fill_start <= t < fill_start + bar:
            beat = (t - fill_start) / tpb
            (groove_01 if beat < 2.0 else roll_23).append(m.note)
    # Groove laeuft auf Beat 0-1 weiter (Kick/Snare/Hihat)
    assert any(n in (36, 38, 42) for n in groove_01), "Groove Beat 0-1 fehlt"
    # Roll: exakt 8 Sechzehntel (Toms/Snare) auf Beat 2-3
    assert len(roll_23) == 8, f"Roll soll 8 Sechzehntel haben, hat {len(roll_23)}"
    assert all(n in (41, 45, 48, 38) for n in roll_23)
    # Fill setzt KEINEN eigenen Crash: im Fill-Takt liegt genau der
    # Groove-eigene Crash (own_metal_8 hat crash auf Beat 0), kein zweiter.
    crash = [t for t, m in events if m.type == 'note_on' and m.velocity > 0
             and m.note == 49 and fill_start <= t < fill_start + bar]
    assert len(crash) == 1, f"Fill soll keinen zweiten Crash setzen: {crash}"


def test_fill_every_resets_per_section():
    from src.midi_out import _build_groove_events
    segments = [("grooves/own_metal_8.mid", 9), ("grooves/own_metal_8.mid", 9)]
    events, tpb = _build_groove_events(segments, rng=random.Random(42),
                                       fill={"every": 4, "at_section_end": False})
    bar = 4 * tpb

    def is_fill(bar_idx):
        t0 = bar_idx * bar
        roll = [t for t, m in events if m.type == 'note_on' and m.velocity > 0
                and m.note in (41, 45, 48, 38)
                and t0 + 2 * tpb <= t < t0 + bar]
        return len(roll) >= 6

    # fill_every=4 innerhalb der Section: Takt 3, 7 (Segment 0), dann 12, 16 (Segment 1)
    assert is_fill(3) and is_fill(7)
    assert is_fill(12) and is_fill(16)
    # NICHT durchlaufend: Takt 11 (durchlaufend) waere Fill, mit Reset nicht
    assert not is_fill(11)


def test_drum_fills_and_crash_variation():
    from src.midi_out import _build_groove_events
    segments = [("grooves/own_metal_8.mid", 8), ("grooves/own_metal_16.mid", 8)]
    all_events, tpb = _build_groove_events(segments, rng=random.Random(42))
    bar = 4 * tpb
    notes = [(t, m.note) for (t, m) in all_events
             if m.type == 'note_on' and m.velocity > 0]
    # Fill: Toms im letzten Takt des ersten Segments (Takt 7)
    fill = [n for (t, n) in notes if 7 * bar <= t < 8 * bar and n in (41, 45, 48)]
    assert len(fill) >= 2, f"kein Fill im letzten Takt: {fill}"
    # Crash-Akzent auf Taktbeginn (0, 4, 8, ...)
    crash = [t for (t, n) in notes if n == 49 and t % bar == 0]
    assert len(crash) >= 3, f"zu wenige Crash-Akzente: {len(crash)}"


def test_fill_events_deterministic():
    from src.groove_builder import fill_events
    assert fill_events(random.Random(42)) == fill_events(random.Random(42))


def test_crash_accent_every_4_bars():
    from src.groove_builder import crash_accent_event
    assert crash_accent_event(0) is not None
    assert crash_accent_event(1) is None
    assert crash_accent_event(4) is not None


def test_ring_out_all_tracks_hold_single_note():
    # Der eine Test pro Spur: im Ausklang existiert kein Event, das NACH der
    # "Eins" des ersten Ausklang-Takts beginnt – jede Spur spielt nur den
    # gehaltenen Ton (Gitarre Powerchord, Bass Grundton, Keys Tonika-Akkord)
    # auf genau dieser "Eins".
    genre = load_genre("metal_mid")
    track = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    ring = track["ring_out"]
    assert ring is not None and ring["bars"] > 0
    start = ring["start_ticks"]
    dur = ring["bars"] * 4 * 480
    # Pro Spur: GENAU so viele Events wie Stimmen, alle auf der "Eins",
    # und kein Doppelanschlag (letzter Schlag vor der Eins ist leer).
    for name, expected in (("gtr_l", 2), ("gtr_r", 2), ("bass", 1), ("keys", 3)):
        in_ring = [ev for ev in track[name] if ev.start >= start]
        assert len(in_ring) == expected, \
            f"{name}: {len(in_ring)} statt {expected} Events im Ausklang"
        assert all(ev.start == start for ev in in_ring), \
            f"{name}: Event beginnt nach der Eins ({[ev.start for ev in in_ring]})"
        assert all(ev.duration == dur for ev in in_ring), \
            f"{name}: Ton nicht ueber die volle Ausklang-Laenge gehalten"
        # kein Doppelanschlag: der Schlag direkt vor der "Eins" ist leer
        lead_in = [ev for ev in track[name] if start - 480 <= ev.start < start]
        assert lead_in == [], \
            f"{name}: Event im Schlag vor der Eins -> Doppelanschlag ({[ev.start for ev in lead_in]})"


def test_fill_before_ring_out_has_tom():
    # Der letzte Takt vor dem Ring-Out bekommt einen Fill (Uebergang in den
    # Schluss, wie bei jedem Abschnittswechsel). Test: Tom im letzten Takt.
    from src.midi_out import _build_groove_events
    genre = load_genre("metal_mid")
    track = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    events, tpb = _build_groove_events(track["groove_segments"],
                                       rng=random.Random(42),
                                       fill=track["fill"], ring_out=track["ring_out"])
    bar = 4 * tpb
    start = track["ring_out"]["start_ticks"]
    toms = [t for t, m in events if m.type == 'note_on' and m.velocity > 0
            and m.note in (41, 45, 48) and start - bar <= t < start]
    assert toms, "Kein Tom im letzten Takt vor dem Ring-Out (Fill fehlt)"


def test_no_double_crash_anywhere():
    # An keiner Position existieren zwei note-49-Events zur selben Zeit
    # (crash_accent_event darf nicht mit einem Groove-Crash kollidieren).
    from src.midi_out import _build_groove_events
    from collections import Counter
    genre = load_genre("metal_mid")
    track = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    events, _ = _build_groove_events(track["groove_segments"],
                                     rng=random.Random(42),
                                     fill=track["fill"], ring_out=track["ring_out"])
    on_times = [t for t, m in events
                if m.type == 'note_on' and m.velocity > 0 and m.note == 49]
    dup = {t for t, c in Counter(on_times).items() if c > 1}
    assert not dup, f"Doppel-Crash bei {sorted(dup)}"


def test_outro_taper_reduces_guitar_events():
    # Die Taper-Takte muessen weniger Gitarren-Events haben als der Durchschnitt
    # der vorhergehenden Takte, UND die Kurve muss monoton fallen.
    genre = load_genre("metal_mid")
    track = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    tpb = 480
    taper_bars = track["taper"]["bars"]  # effektiv (zeitbasiert gekuerzt)
    assert taper_bars > 0, "outro_taper_bars muss gesetzt sein"
    ring_bars = track["ring_out"]["bars"]
    total = track["total_bars"]
    taper_start = total - ring_bars - taper_bars
    per_bar = {}
    for ev in track["gtr_l"]:
        bar = ev.start // (4 * tpb)
        per_bar[bar] = per_bar.get(bar, 0) + 1
    taper_counts = [per_bar.get(b, 0) for b in range(taper_start, taper_start + taper_bars)]
    prec_counts = [per_bar.get(b, 0) for b in range(taper_start - taper_bars, taper_start)]
    prev_avg = sum(prec_counts) / len(prec_counts) if prec_counts else 1.0
    taper_avg = sum(taper_counts) / len(taper_counts) if taper_counts else 0.0
    assert taper_avg < prev_avg, (
        f"Taper {taper_avg} nicht duenner als Vorher {prev_avg}")
    # Monoton nicht-steigend (faellt, steigt nie) + mindestens ein echter Abstieg
    for x, y in zip(taper_counts, taper_counts[1:]):
        assert y <= x, f"Taper steigt an: {taper_counts}"
    assert any(y < x for x, y in zip(taper_counts, taper_counts[1:])), \
        f"Taper faellt nie: {taper_counts}"


def test_schluss_time_caps():
    # Zeit-Obergrenzen: effektive Taper-Dauer < 12 s, Ring-Out < 6 s (aus BPM).
    import yaml
    import os
    cfg = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                       "config", "test_cases.yaml")
    with open(cfg, "r", encoding="utf-8") as f:
        cases = yaml.safe_load(f)
    for case in cases:
        genre = load_genre(case["genre"])
        bpm = case["bpm"]
        track = build_track(genre, case["mode"], case["root"], case["seed"],
                            "grooves", bpm=bpm)
        if track["ring_out"] is None:
            continue
        ring_sec = track["ring_out"]["bars"] * 4 * 60 / bpm
        tap_sec = track["taper"]["bars"] * 4 * 60 / bpm
        assert ring_sec <= 6.0 + 1e-9, f"{case['genre']}: Ring-Out {ring_sec:.1f}s > 6s"
        assert tap_sec <= 12.0 + 1e-9, f"{case['genre']}: Taper {tap_sec:.1f}s > 12s"


def test_ring_out_drums_only_crash():
    from src.midi_out import _build_groove_events
    genre = load_genre("metal_mid")
    track = build_track(genre, "phrygian_dominant", "A", 42, "grooves", bpm=140)
    ring = track["ring_out"]
    events, _ = _build_groove_events(track["groove_segments"],
                                     rng=random.Random(42),
                                     fill=track["fill"], ring_out=ring)
    start = ring["start_ticks"]
    after = [(t, m) for t, m in events
             if m.type == 'note_on' and m.velocity > 0 and t >= start]
    assert len(after) == 1 and after[0][1].note == 49, \
        f"Drums: genau ein Crash auf der Eins, bekam {[(t, m.note) for t, m in after]}"


def test_derive_seed_deterministic_and_distinct():
    from src.arrange import derive_seed
    # deterministisch
    assert derive_seed(42, "section", 0) == derive_seed(42, "section", 0)
    # unterschiedliche Labels -> unterschiedliche Seeds
    assert derive_seed(42, "section", 0) != derive_seed(42, "section", 1)
    assert derive_seed(42, "a") != derive_seed(42, "b")
    assert derive_seed(42, "a") != derive_seed(43, "a")


def test_derive_seed_section_backward_compatible():
    from src.arrange import derive_seed
    # Section-Untersamen bleiben exakt der alte Algorithmus – friert die
    # Reproduzierbarkeit bereits gerenderter Tracks ein.
    for seed in (42, 7, 99, 12345):
        for i in range(5):
            assert derive_seed(seed, "section", i) == seed * 1000 + i * 77


def test_groove_segments_concatenate():
    segments = [("grooves/own_metal_8.mid", 4), ("grooves/own_metal_16.mid", 4)]
    path = "/tmp/btm_test_drums.mid"
    _write_groove_segments(segments, path, 140)
    mid = mido.MidiFile(path)
    max_t = 0
    for tr in mid.tracks:
        t = 0
        for m in tr:
            t += m.time
            if not m.is_meta:
                max_t = max(max_t, t)
    # 8 Takte = 8 * 4 * tpb (tpb kommt aus der Groove-Datei)
    tpb = mid.ticks_per_beat
    assert max_t >= 8 * 4 * tpb - tpb // 2
    # Kick im zweiten Segment (ab Takt 4) vorhanden
    kicks = []
    for tr in mid.tracks:
        t = 0
        for m in tr:
            t += m.time
            if m.type == 'note_on' and m.note == 36 and m.velocity > 0:
                kicks.append(t)
    assert any(4 * 4 * tpb <= k < 5 * 4 * tpb for k in kicks), "No kick at start of segment 2"


def test_groove_loop_ignores_note_off_past_bar_line():
    # 1-Takt-Groove, dessen letztes Note-off 96 Ticks hinter dem Taktstrich liegt
    from src.midi_out import _groove_segment_events
    tpb = 480
    mid = mido.MidiFile(ticks_per_beat=tpb)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.Message('note_on', note=36, velocity=100, time=0))
    tr.append(mido.Message('note_off', note=36, velocity=0, time=96))
    tr.append(mido.Message('note_on', note=42, velocity=80, time=3 * tpb + tpb // 2 - 96))
    tr.append(mido.Message('note_off', note=42, velocity=0, time=tpb // 2 + 96))
    path = "/tmp/btm_test_overhang.mid"
    mid.save(path)
    events, _ = _groove_segment_events(path, 4)
    kick_bars = {t // (4 * tpb) for t, m in events
                 if m.type == 'note_on' and m.note == 36 and m.velocity > 0}
    assert kick_bars == {0, 1, 2, 3}
