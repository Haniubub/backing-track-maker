import hashlib
import os
from dataclasses import dataclass
from typing import List

from . import theory
from . import harmony
from . import riff
from . import bass
from . import groove_analysis
from .model import NoteEvent
from .theory import clamp_to_range


@dataclass(frozen=True)
class Section:
    name: str
    bars: int
    instruments: List[str]
    groove: str
    progression: List[int]


VALID_INSTRUMENTS = ("drums", "bass", "keys", "guitar")


def load_arrangement(genre: dict, default_bars: int = 16) -> List[Section]:
    """Liest genre["arrangement"] (Liste von Section-Dicts) mit Validierung.

    Ohne arrangement-Feld wird eine einzige Section über alle Takte
    mit allen Instrumenten erzeugt (Rückwärtskompatibilität).
    """
    raw = genre.get("arrangement")
    if raw is None:
        return [Section(name="main", bars=default_bars,
                        instruments=list(VALID_INSTRUMENTS),
                        groove=genre.get("groove", "own_metal_8.mid"),
                        progression=genre.get("progression", [0]))]

    if not isinstance(raw, list) or len(raw) == 0:
        raise ValueError("arrangement must be a non-empty list of sections")

    sections = []
    for sec in raw:
        name = sec.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError("arrangement section must have a 'name'")
        bars = sec.get("bars")
        if not isinstance(bars, int) or bars <= 0:
            raise ValueError(f"arrangement section '{name}': bars must be a positive integer")
        instruments = sec.get("instruments", list(VALID_INSTRUMENTS))
        if not isinstance(instruments, list) or len(instruments) == 0:
            raise ValueError(f"arrangement section '{name}': instruments must be a non-empty list")
        for inst in instruments:
            if inst not in VALID_INSTRUMENTS:
                raise ValueError(f"arrangement section '{name}': unknown instrument '{inst}'")
        groove = sec.get("groove", "own_metal_8.mid")
        if not isinstance(groove, str) or not groove:
            raise ValueError(f"arrangement section '{name}': groove must be a filename")
        progression = sec.get("progression", [0])
        if not isinstance(progression, list) or len(progression) == 0:
            raise ValueError(f"arrangement section '{name}': progression must be a non-empty list")
        if not all(isinstance(x, int) and 0 <= x <= 6 for x in progression):
            raise ValueError(f"arrangement section '{name}': progression must contain integers 0..6")
        sections.append(Section(name=name, bars=bars, instruments=instruments,
                                groove=groove, progression=progression))
    return sections


def derive_seed(base_seed, *labels):
    """Deterministische Untersamen-Ableitung aus Basis-Seed + Labels.

    Rückwärtskompatibel: Der bisherige Section-Algorithmus
    (base_seed * 1000 + i * 77) bleibt unverändert, damit bereits gerenderte
    Tracks bei gleichem Seed identisch reproduzierbar bleiben. Nur neue
    Komponenten (Labels != "section") nutzen die kollisionsarme sha256-
    Ableitung.
    """
    if labels and labels[0] == "section":
        # bisheriger Algorithmus, unverändert für Reproduzierbarkeit
        return base_seed * 1000 + labels[1] * 77
    h = hashlib.sha256(f"{base_seed}:{':'.join(map(str, labels))}".encode()).hexdigest()
    return int(h[:8], 16)


def _shift(events: List[NoteEvent], offset_ticks: int) -> List[NoteEvent]:
    return [NoteEvent(start=ev.start + offset_ticks, duration=ev.duration,
                      pitch=ev.pitch, velocity=ev.velocity)
            for ev in events]


def _ring_out(events: List[NoteEvent], start_ticks: int,
              held_pitches: List[int], duration_ticks: int,
              velocity: int = 100, gap_ticks: int = 480) -> List[NoteEvent]:
    """Ausklang: alle Events ab dem Schlag vor der "Eins" entfernen, ansonsten halten.

    Jeder Track erhaelt einen einzigen gehaltenen Ton (bzw. Akkord) auf der
    "Eins" des ersten Ausklang-Takts, ueber die volle Ausklang-Laenge. Damit der
    Schlussakkord als EIN Anschlag kommt, wird auch der letzte Schlag davor
    geleert – sonst verschleift der letzte Riff-Ton (oft derselbe Powerchord)
    mit der "Eins" zu einem Doppelanschlag. Kein Event beginnt nach der "Eins".
    """
    kept = [ev for ev in events if ev.start < start_ticks - gap_ticks]
    for p in held_pitches:
        kept.append(NoteEvent(start=start_ticks, duration=duration_ticks,
                              pitch=p, velocity=velocity))
    return kept


def _taper_guitar(events, taper_start, taper_bars, ticks_per_beat):
    """Duenn das Riff in den Taper-Takten GRADUELL aus (dichter Anlauf zum Ende).

    Profi-Standard: Fade frueh genug beginnen (outro_taper_bars, nicht zu kurz)
    und die Pegel LOGARITHMISCH absenken (menschliche Lautstaerke-Wahrnehmung),
    nicht linear. Betonte Schlaeg (Beat 0 und 2) bleiben am laengsten; welche
    weiteren entfallen, entscheidet deterministisch ein rng. Velocity log auf 0.6.
    """
    import random as _random
    import math

    by_bar = {b: [] for b in range(taper_start, taper_start + taper_bars)}
    for ev in events:
        bar = ev.start // (4 * ticks_per_beat)
        if bar in by_bar:
            by_bar[bar].append(ev)
    bars_sorted = sorted(by_bar)
    n = len(bars_sorted)
    rng = _random.Random(taper_start * 7919 + len(events))

    # keep-Anteil je Takt: LOG-Kurve 0.75 -> 0.15 (perzeptuell gleichmaessig),
    # streng monoton fallend.
    def keep_frac(i):
        if n <= 1:
            return 0.15
        return 0.75 * (0.15 / 0.75) ** (i / (n - 1))

    keeps = []
    prev = None
    for i, bar in enumerate(bars_sorted):
        keep = max(1, round(keep_frac(i) * len(by_bar[bar])))
        if prev is not None:
            keep = min(keep, max(1, prev - 1))  # garantierter Fall
        keeps.append(max(1, keep))
        prev = keeps[-1]

    def beat(ev, bar):
        return (ev.start - bar * 4 * ticks_per_beat) / ticks_per_beat

    # Zu behaltende Events je Takt: Akzent (Beat 0/2) zuerst, Root vor Quinte,
    # der Rest deterministisch ueber rng.
    keep_start = {}
    for i, bar in enumerate(bars_sorted):
        evs = by_bar[bar]
        ordered = []
        for ev in evs:
            bt = beat(ev, bar)
            accented = 0 if (abs(bt) < 0.01 or abs(bt - 2.0) < 0.01) else 1
            # Root (niedrigste Tonhoehe am Start) wird bevorzugt -> weniger Powerchords
            same_start = [e.pitch for e in evs if e.start == ev.start]
            fifth = 1 if (len(same_start) > 1 and ev.pitch == max(same_start)) else 0
            ordered.append((accented, fifth, rng.random(), ev))
        ordered.sort(key=lambda x: (x[0], x[1], x[2]))
        keep_start[bar] = set(id(e) for _, _, _, e in ordered[:keeps[i]])

    out = []
    for ev in events:
        bar = ev.start // (4 * ticks_per_beat)
        if bar not in by_bar:
            out.append(ev)
            continue
        if id(ev) not in keep_start[bar]:
            continue  # ausgeduennnt
        i = bars_sorted.index(bar)
        # Velocity-Log-Kurve: 0 dB -> -4.4 dB (0.6), linear in dB
        db = -4.4 * i / max(1, n - 1) if n > 1 else -4.4
        factor = 10 ** (db / 20.0)
        out.append(NoteEvent(start=ev.start, duration=ev.duration, pitch=ev.pitch,
                             velocity=max(1, int(round(ev.velocity * factor)))))
    return out


def cap_bars_by_time(bars: int, bpm: float, cap_seconds: float) -> int:
    """Begrenzt eine Taktanzahl auf eine zeitliche Obergrenze.

    Takt-Dauer = bars * 4 Schlaeg * 60 / bpm. Liegt die Dauer ueber cap_seconds,
    wird die Taktzahl gekuerzt. Deterministische reine Funktion.
    """
    if bars <= 0:
        return 0
    bar_seconds = 4 * 60 / bpm
    within = int(cap_seconds / bar_seconds)
    return max(1, min(bars, within))


def build_track(genre: dict, mode: str, root: str, seed: int,
                groove_dir: str, ticks_per_beat: int = 480,
                bpm: float = 120) -> dict:
    """Erzeugt alle Spuren über die Songform.

    Rückgabe: {
        "sections": [Section],         # Groove-Segmente für midi_out
        "groove_segments": [(path, bars), ...],
        "gtr_l": [NoteEvent], "gtr_r": [NoteEvent],
        "bass": [NoteEvent], "keys": [NoteEvent],
        "total_bars": int,
    }
    """
    sections = load_arrangement(genre)
    scale = theory.MODES[mode]
    root_midi = theory.note_name_to_midi(root)
    bass_low, bass_high = genre["bass_range"]

    gtr_l, gtr_r, bass_notes = [], [], []
    keys_notes = []
    keys_prev = None  # letzte Keys-Lage -> verbindet Stimmfuehrung ueber Sections
    groove_segments = []

    bar_offset = 0
    for i, sec in enumerate(sections):
        sec_seed = derive_seed(seed, "section", i)
        groove_name = sec.groove if sec.groove.endswith(".mid") else sec.groove + ".mid"
        groove_path = os.path.join(groove_dir, groove_name)
        offset_ticks = bar_offset * 4 * ticks_per_beat

        # Drums: Segment für den Groove dieses Abschnitts
        groove_segments.append((groove_path, sec.bars))

        if "guitar" in sec.instruments:
            kicks = groove_analysis.kick_beats(groove_path, sec.bars, ticks_per_beat)
            snares = groove_analysis.snare_beats(groove_path, sec.bars, ticks_per_beat)
            sec_genre = dict(genre)
            sec_genre["progression"] = sec.progression
            g_l = riff.generate_riff(mode, root, sec.bars, sec_genre, kicks,
                                     "guitar", seed=sec_seed,
                                     snare_beats=snares, ticks_per_beat=ticks_per_beat)
            g_r = riff.generate_riff(mode, root, sec.bars, sec_genre, kicks,
                                     "guitar", seed=sec_seed,
                                     snare_beats=snares, ticks_per_beat=ticks_per_beat)
            gtr_l += _shift(g_l, offset_ticks)
            gtr_r += _shift(g_r, offset_ticks)
            if "bass" in sec.instruments:
                bass_notes += _shift(
                    bass.derive_bass(g_l, bass_low, bass_high,
                                     follow=genre["bass_follow"],
                                     velocity_scale=genre["bass_velocity_scale"],
                                     ticks_per_beat=ticks_per_beat),
                    offset_ticks)

        if "bass" in sec.instruments and "guitar" not in sec.instruments:
            # Bass ohne Gitarre: Grundton der Harmonie als Viertelnoten.
            # (Der Ausklang am Ende wird spaeter als einheitlicher Ring-Out
            #  fuer alle Spuren gesetzt, siehe unten.)
            for bar in range(sec.bars):
                degree = harmony.progression_degree(sec.progression, bar)
                tones = harmony.chord_tones(
                    scale, degree, root_midi,
                    genre.get("chord_qualities", {}))
                bass_pitch = clamp_to_range([tones[0]], bass_low, bass_high)[0]
                bar_start = (bar_offset + bar) * 4 * ticks_per_beat
                for beat in range(4):
                    bass_notes.append(NoteEvent(
                        start=bar_start + beat * ticks_per_beat,
                        duration=ticks_per_beat,
                        pitch=bass_pitch,
                        velocity=90,
                    ))

        if "keys" in sec.instruments:
            # Keys als zeitbehaftete Events: der Akkord wird pro Takt nach
            # keys_pattern gespielt (Default: Viertel-Arpeggio). Die Starts
            # sind relativ zum Section-Anfang und werden hier verschoben,
            # damit die Keys NUR in ihren Sections spielen (z.B. nie während
            # eines Intro ohne Keys) und mit Gitarre/Bass synchron bleiben –
            # vorher starteten sie immer bei Takt 0.
            sec_keys, sec_keys_prev = harmony.keys_notes(
                scale, root_midi, sec.bars, sec.progression,
                theory.RANGES["keys"],
                voicing=genre.get("keys_voicing", "triad"),
                chord_qualities=genre.get("chord_qualities", {}),
                keys_pattern=genre.get("keys_pattern"),
                keys_patterns=genre.get("keys_patterns"),
                ticks_per_beat=ticks_per_beat,
                seed=sec_seed,
                start_prev=keys_prev)
            keys_notes += _shift(sec_keys, bar_offset * 4 * ticks_per_beat)
            keys_prev = sec_keys_prev

        bar_offset += sec.bars

    # Harmonische Funktionen pro Section (T/S/D/M) – Metadaten für
    # spätere Spannungs-/Kadenz-Logik, jetzt schon im Track dokumentiert.
    harmonic_functions = [
        [harmony.chord_function(scale, d) for d in sec.progression]
        for sec in sections
    ]

    # Drum-Fill-Konfiguration (periodisch + Section-Ende + Schluss-Fill), aus dem Genre.
    fill = {
        "every": genre.get("fill_every"),
        "at_section_end": genre.get("fill_at_section_end", True),
        "outro_fill_bars": genre.get("outro_fill_bars", 1),
    }

    # Schluss/Ausklang: in den letzten ring_out_bars Takten spielt JEDE Spur
    # einen einzigen gehaltenen Ton ueber die volle Laenge – Gitarre einen
    # Powerchord, Bass den Grundton, Keys den Tonika-Akkord. (Drums: nur ein
    # Crash auf der Eins, gehandhabt in midi_out.) Kein Event beginnt nach
    # der "Eins" des ersten Ausklang-Takts.
    # Zeit-Obergrenzen fuer den Schluss: Taper <= 12 s, Ring-Out <= 6 s
    # (aus dem BPM berechnet) - schnelle Genres behalten 8, Doom @55 wird gekuerzt.
    ring_out_bars = cap_bars_by_time(genre.get("ring_out_bars", 0), bpm, 6.0)
    ring_out = None
    if ring_out_bars > 0:
        start_ticks = (bar_offset - ring_out_bars) * 4 * ticks_per_beat
        duration = ring_out_bars * 4 * ticks_per_beat
        root = clamp_to_range([root_midi], bass_low, bass_high)[0]
        # Gitarre: Powerchord (Grundton + Quinte), in den Gitarren-Umfang gelegt
        gtr_low, gtr_high = genre["root_range"]
        gtr_root = clamp_to_range([root_midi], gtr_low, gtr_high)[0]
        gtr_fifth = gtr_root + 7
        # Keys: Tonika-Akkord (Grundton, Terz, Quinte), mittlere Lage
        tonic = harmony.chord_tones(scale, 0, root_midi)
        k_low, k_high = theory.RANGES["keys"]
        keys_chord = sorted(clamp_to_range(list(tonic), k_low, k_high))
        # Bass: Grundton (in den Bass-Umfang gelegt)
        bass_root = clamp_to_range([root_midi], bass_low, bass_high)[0]

        gtr_l = _ring_out(gtr_l, start_ticks, [gtr_root, gtr_fifth], duration,
                          gap_ticks=ticks_per_beat)
        gtr_r = _ring_out(gtr_r, start_ticks, [gtr_root, gtr_fifth], duration,
                          gap_ticks=ticks_per_beat)
        bass_notes = _ring_out(bass_notes, start_ticks, [bass_root], duration,
                               gap_ticks=ticks_per_beat)
        keys_notes = _ring_out(keys_notes, start_ticks, keys_chord, duration,
                               gap_ticks=ticks_per_beat)
        ring_out = {"start_ticks": start_ticks, "bars": ring_out_bars}

    # Dichter Anlauf zum Ende: in den letzten outro_taper_bars Takten VOR dem
    # Ring-Out wird das Riff ausgeduennn (mehr Ruhe, leiser, weniger Powerchords).
    taper_bars = cap_bars_by_time(genre.get("outro_taper_bars", 0), bpm, 12.0)
    # Bei outro_fill_bars > 1 (Betonungs-Schluss) wird kein Taper angewendet.
    if taper_bars > 0 and ring_out and genre.get("outro_fill_bars", 1) <= 1:
        taper_start = bar_offset - ring_out["bars"] - taper_bars
        gtr_l = _taper_guitar(gtr_l, taper_start, taper_bars, ticks_per_beat)
        gtr_r = _taper_guitar(gtr_r, taper_start, taper_bars, ticks_per_beat)

    return {
        "sections": sections,
        "groove_segments": groove_segments,
        "gtr_l": gtr_l,
        "gtr_r": gtr_r,
        "bass": bass_notes,
        "keys": keys_notes,
        "total_bars": bar_offset,
        "harmonic_functions": harmonic_functions,
        "fill": fill,
        "ring_out": ring_out,
        "taper": {"bars": taper_bars},
    }
