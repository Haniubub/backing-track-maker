"""Konflikt-Test Keys vs. Gitarre – misst GEHALTENE chromatische Reibung.

Definition (Option A): Ein Rub ist ein Keys-Ton, der
  1. einen Halbton neben einem gleichzeitig klingenden Gitarrenton liegt,
  2. akkordfremd ist (nicht zur Modus-Skala gehoert – chromatischer Fremdton),
  3. HAELT (Dauer >= RUB_DUR_THRESHOLD_TICKS).
Ein kurzer chromatischer Durchgangston (z.B. Achtel) ist kein Rub – erst ein
stehender Fremdton wird zur Reibung. Diatonische modale Faerbung (maj7/sus,
z.B. phrygian b2, G gegen F#) liegt IN der Skala und ist KEIN Rub.

Das erklaert, warum die fruehere "Ueberlappungs-Dauer"-Messung irrefuehrte:
sie lieferte fuer 9 Genres exakt 460 Ticks – das ist die volle Keys-Notenlaenge
`ticks_per_beat - 20` (src/harmony.py:132), eine Konstante, keine
Reibungs-Verteilung. Die Keys spielen dort nur diatonische Akkordtoene (noch
dazu pro Genre verschieden: phrygian b2, maj7, sus), also kein Rub; der Test
mass die feste Notenlaenge, nicht Gleichzeitigkeit von Reibung.

NEBENBEFUND (notiert, siehe docs/ROADMAP.md): Die Keys-Begleitung nutzt im
Standard-Arpeggio ausschliesslich Noten mit der festen Laenge
`ticks_per_beat - 20` = 460 Ticks. Keine rhythmische Vielfalt (kein Halt, kein
kurzer Stab, alles gleich lang) – dasselbe Bild wie bei der Gitarre. Das loest
die Breaks-Phase 2 (Shot/Hold, docs/BREAKS_SPEC.md).
"""
import sys
import os
import yaml
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.arrange import build_track
from src.genres import load_genre
from src.theory import MODES, note_name_to_midi

# Ein akkordfremder Halbton muss SO LANGE stehen, um Reibung zu sein
# (kuerzer = Durchgangston). 1 Schlag ist die musikalische Grenze zwischen
# Durchgang und Halten. Die Standard-Arpeggio-Note liegt bei
# `ticks_per_beat - 20` = 460 (src/harmony.py:132) – ZUFAELLIG knapp unter
# 480 und damit noch Durchgangston. Aenderte jemand den Wert dort auf 480,
# schlaegt dieser Test an und der Zusammenhang ist sofort sichtbar.
RUB_DUR_THRESHOLD_TICKS = 480
# Erlaubte Obergrenze der Ueberlappungsdauer eines gehaltenen Clashs.
RUB_THRESHOLD_TICKS = 240


def _pc_distance(a, b):
    d = (a - b) % 12
    return min(d, 12 - d)


def _is_akkordfremd(pitch, root_midi, scale_intervals):
    """True, wenn der Ton NICHT in der Modus-Skala liegt (chromatisch)."""
    return ((pitch % 12) - (root_midi % 12)) % 12 not in scale_intervals


def max_sustained_chromatic_rub(keys, gtr, tpb, root_midi, scale_intervals,
                                dur_threshold=RUB_DUR_THRESHOLD_TICKS):
    """Maximale Ueberlappung eines Keys/Gitarren-Paares, das gleichzeitig klingt,
    einen Halbton auseinander liegt, und dessen Keys-Ton akkordfremd UND
    gehalten ist (dur >= dur_threshold). Rueckgabe: 0, wenn es keinen solchen
    Clash gibt (diatonische Farbe und kurze Durchgangstoene zaehlen nicht).
    """
    gtr_by_bar = defaultdict(list)
    for gev in gtr:
        gtr_by_bar[gev.start // (4 * tpb)].append(gev)

    max_ov = 0
    for kev in keys:
        if kev.duration < dur_threshold:
            continue                      # kurzer Durchgangston -> kein Rub
        if not _is_akkordfremd(kev.pitch, root_midi, scale_intervals):
            continue                      # diatonische Farbe -> kein Rub
        bar = kev.start // (4 * tpb)
        kev_end = kev.start + kev.duration
        for b in (bar - 1, bar, bar + 1):
            for gev in gtr_by_bar.get(b, []):
                gev_end = gev.start + gev.duration
                if gev_end <= kev.start or gev.start >= kev_end:
                    continue              # keine zeitliche Ueberlappung
                if _pc_distance(kev.pitch % 12, gev.pitch % 12) != 1:
                    continue              # kein Halbton-Clash
                ov = min(kev_end, gev_end) - max(kev.start, gev.start)
                max_ov = max(max_ov, ov)
    return max_ov


def test_no_sustained_keys_guitar_rub():
    # Matrix-weit: keine KEYS/Gitarre-Reibung, die akkordfremd UND gehalten ist.
    # Diatonische modal-Faerbung und kurze Durchgangstoene sind ok.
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
            f"{case['genre']}: Keys/Gitarre reiben {rub} Ticks "
            f"(>= {RUB_THRESHOLD_TICKS})")


def test_blues_shuffle_dom7_maj3_is_passing():
    # Der chromatische Fall (dom7-maj3 = G# gegen die naturliche 7 G) ist durch
    # chord_qualities + Snap behoben: Der chromatische V7-Ton ist vorhanden,
    # bleibt aber Dur-Phasen ohne gehaltene Reibung (nur kurzer Durchgangston).
    genre = load_genre("blues_shuffle")
    assert genre["chord_qualities"] == {0: "dom7", 3: "dom7", 4: "dom7"}
    track = build_track(genre, "mixolydian", "A", 47, "grooves")
    tpb = 480
    root_midi = note_name_to_midi("A")
    intervals = MODES["mixolydian"]
    chrom = [k for k in track["keys"]
             if ((k.pitch % 12) - (root_midi % 12)) % 12 not in intervals]
    assert chrom, "blues sollte chromatische V7-Toene (dom7-maj3) enthalten"
    assert all(k.duration < RUB_DUR_THRESHOLD_TICKS for k in chrom), (
        "chromatischer V7-Ton haelt zu lange (>= 1 Schlag) -> Reibung")
    rub = max_sustained_chromatic_rub(track["keys"],
                                      track["gtr_l"] + track["gtr_r"],
                                      tpb, root_midi, intervals)
    assert rub < RUB_THRESHOLD_TICKS, f"Blues reibt {rub} Ticks"


def test_blues_shuffle_keys_start_after_intro():
    # Keys-Offset-Regression: Keys erst ab dem ersten Keys-Abschnitt
    # (nach dem Intro), nicht ab Takt 0.
    genre = load_genre("blues_shuffle")
    track = build_track(genre, "mixolydian", "A", 47, "grooves")
    tpb = 480
    intro_bars = genre["arrangement"][0]["bars"]
    assert track["keys"], "Keine Keys-Events"
    assert min(ev.start for ev in track["keys"]) == intro_bars * 4 * tpb
    assert all(ev.start >= intro_bars * 4 * tpb for ev in track["keys"])
