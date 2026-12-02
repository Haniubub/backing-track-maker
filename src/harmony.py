from typing import List

from .theory import clamp_to_range


def progression_degree(progression: List[int], bar: int) -> int:
    """Grad der Akkordfolge für Takt bar (zyklisch über die Liste)."""
    return progression[bar % len(progression)]


# Akkord-Qualitäten: Halbton-Offsets vom Akkord-Grundton.
# Im Genre-YAML werden sie über die SKALENSTUFE (0..6) zugeordnet,
# nicht über absolute Töne – so gilt dieselbe Zuordnung in jedem
# Modus und jeder Tonart (Stufe 4 = V-Akkord, egal ob mixolydisch
# oder dorisch; nur die konkreten Töne entstehen aus dem Modus).
CHORD_QUALITIES = {
    "dom7": [0, 4, 7, 10],  # Dominantsept (Grundton, gr. Terz, Quinte, kl. Septime)
}


def chord_function(scale: List[int], degree: int) -> str:
    """Harmonische Funktion eines Grads (funktionale Harmonielehre).

    - 'T' Tonika (Grad 0)
    - 'S' Subdominante (Grad 3 = 4. Stufe)
    - 'D' Dominante (Grad 4 = 5. Stufe)
    - 'M' Mediante/Nebenstufe (alle übrigen)

    Grundlage für Kadenz-Hierarchien und Spannungsbögen (T = Ruhe,
    D = Spannung, S = vermittelnd).
    """
    d = degree % len(scale)
    if d == 0:
        return "T"
    if d == 4:
        return "D"
    if d == 3:
        return "S"
    return "M"


def chord_tones(scale: List[int], degree: int, root_midi: int,
                qualities: dict = None) -> List[int]:
    """Akkordtöne für den Grad aus der Skala.

    Standard: diatonischer Dreiklang durch Drittel-Schichtung
    (modale Akkorde): Grad d = Töne auf Stufe d, d+2, d+4.

    qualities: Abbildung Skalenstufe (0..6) -> Qualitätsname aus
    CHORD_QUALITIES (z.B. {4: "dom7"}). Die Qualität wird relativ
    zum Grad-Grundton gebaut (stufenbasiert, nicht absolut), daher
    gilt dieselbe Zuordnung in jedem Modus und jeder Tonart.
    Alles nicht Genannte bleibt beim diatonischen Dreiklang.
    """
    if qualities is None:
        qualities = {}
    if degree in qualities:
        name = qualities[degree]
        if name not in CHORD_QUALITIES:
            raise ValueError(f"Unknown chord quality '{name}'")
        root = root_midi + scale[degree]
        return [root + off for off in CHORD_QUALITIES[name]]
    n = len(scale)
    return [root_midi + scale[(degree + k) % n] for k in (0, 2, 4)]


def keys_notes(scale: List[int], root_midi: int, bars: int,
               progression: List[int], instrument_range,
               voicing: str = "triad",
               chord_qualities: dict = None,
               keys_pattern: list = None,
               keys_patterns: list = None,
               ticks_per_beat: int = 480,
               seed: int = None,
               start_prev: list = None):
    """Erzeugt die Keys-Begleitung als Liste von NoteEvent (relative Starts).

    Pro Takt wird der Akkord stimmgeführt (Block-Voice-Leading, voice_lead:
    minimale Gesamtbewegung der Lage zum vorherigen Akkord; erster Akkord
    mittlere Lage). Darüber liegt die rhythmische Figur – Standard das
    Viertel-Arpeggio (1-3-5-3 Dreiklang, 1-3-5-7 Vierklang), oder per
    keys_pattern/keys_patterns eine Stab-/Comping-Figur. Block-Voice-
    Leading hält die Lage stabil (kein Tastatur-Ratschen) und bewegt bei
    Akkordwechsel nur die nötigsten Stimmen – musikalische Tatsache im Code,
    keine Dosierung.

    voicing: "triad" = Block-Voice-Leading (voice_lead); "raw" = Grundton-
              Lage ohne Stimmführung (A/B-Vergleich).
    chord_qualities: stufenbasierte Akkord-Qualitäten (siehe chord_tones).

    keys_pattern (optional): feste Figur pro Takt – Liste von {beat, dur, tone}:
        beat: Schlagposition (0.0-4.0, gern 1.5 für Offbeat)
        dur:  Dauer in Schlägen (kurz = Stab, lang = gehalten)
        tone: Position in der gegriffenen Lage (0=unterster Ton).
    keys_patterns (optional): POOL von Figuren; der Seed wählt pro Takt eine –
      die Keys variieren mit dem Track-Seed UND im Song (echtes Comping).
    """
    from .model import NoteEvent
    from .voicing import voice_lead
    import random
    if voicing not in ("triad", "raw"):
        raise ValueError(
            f"keys_voicing '{voicing}' not implemented (only 'triad', 'raw')")
    low, high = instrument_range

    rng = random.Random(seed) if (keys_patterns is not None and seed is not None) else None

    events = []
    # vorherige Lage (Block-Voice-Leading); start_prev verbindet Sections
    prev = start_prev
    for bar in range(bars):
        degree = progression_degree(progression, bar)
        pcs = chord_tones(scale, degree, root_midi, chord_qualities)
        if voicing == "raw":
            chord = clamp_to_range(list(pcs), low, high)
        else:
            chord = voice_lead(prev, pcs, low, high)
            prev = chord

        if keys_patterns is not None:
            figure = keys_patterns[rng.randrange(len(keys_patterns))] if rng else keys_patterns[0]
        elif keys_pattern is not None:
            figure = keys_pattern
        else:
            figure = None

        if figure is None:
            seq = [0, 1, 2, 3] if len(chord) == 4 else [0, 1, 2, 1]
            for beat, role in enumerate(seq):
                events.append(NoteEvent(
                    start=(bar * 4 + beat) * ticks_per_beat,
                    duration=ticks_per_beat - 20,
                    pitch=chord[role % len(chord)],
                    velocity=100))
        else:
            # Stabs: tone = Position in der stimmgeführten Lage (0=unterster).
            # Start = (bar*4 + beat) in Ticks.
            for p in figure:
                events.append(NoteEvent(
                    start=int(round((bar * 4 + p["beat"]) * ticks_per_beat)),
                    duration=int(round(p["dur"] * ticks_per_beat)),
                    pitch=chord[p["tone"] % len(chord)],
                    velocity=p.get("velocity", 100)))
    return events, prev
