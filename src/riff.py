import random
from typing import List, Set

from .model import NoteEvent
from .theory import MODES, clamp_to_range, note_name_to_midi
from .cells import cell_events, cell_span
from .markov import MarkovChain
from .modes import load_mode
from . import harmony as harmony_mod


def _build_weights(states, root_midi, characteristic_pitches,
                   stay_w, step_w, leap_w,
                   stay_on_char, boost, return_to_root):
    """Baut die Übergangsgewichte der Tonhöhen-Kette.

    Regel 0: Tritonus-Sprünge (exakt 6 Halbtöne) sind verboten -
             sie zerstören das modale Gefühl (Gewicht wird auf 0 gesetzt).
    Regel 1: Übergang zu charakteristischen Stufen wird boostet, das
             Verweilen auf einer charakteristischen Stufe abgewertet,
             Rückkehr zum Grundton von dort boostet.
    """
    weights = {}
    for i, from_note in enumerate(states):
        for j, to_note in enumerate(states):
            if i == j:
                w = stay_w
            elif abs(i - j) == 1:
                w = step_w
            else:
                w = leap_w
            # Regel 0: Tritonus-Sprung verbieten
            if i != j and abs(from_note - to_note) == 6:
                w = 0.0
            # Regel 1: charakteristische Stufen
            if from_note == to_note and from_note in characteristic_pitches:
                w *= stay_on_char
            elif to_note in characteristic_pitches:
                w *= boost
            elif from_note in characteristic_pitches and to_note == root_midi:
                w *= return_to_root
            weights[(from_note, to_note)] = w
    return weights


def _couple_chain(chain, chord_set, coupling, chord_boost, up_boost_max):
    """Kette für einen Anschlag: interpoliert zwischen Akkordton-Betonung
    (coupling 0.0 = entkoppelt) und Durchgangston-Betonung (coupling 1.0 =
    starre Kopplung). Die Regel (down->Akkordton, up->Durchgangston) ist
    modal und steht hier im Code; das Genre dosiert nur die Stärke.
    """
    new_weights = {}
    for (frm, to), w in chain.weights.items():
        if frm == to:
            w_base = w
            w_coupled = w
        elif to in chord_set:
            # Akkordton: betont bei coupling 0, neutral bei coupling 1
            w_base = w * chord_boost
            w_coupled = w * 1.0
        else:
            # Durchgangston: neutral bei coupling 0, betont bei coupling 1
            w_base = w * 1.0
            w_coupled = w * up_boost_max
        # lineare Interpolation der Gewichte (nicht der Faktoren)
        new_weights[(frm, to)] = w_base * (1.0 - coupling) + w_coupled * coupling
    return MarkovChain(chain.states, new_weights, chain.temperature)


def generate_riff(mode: str,
                  root: str,
                  bars: int,
                  genre: dict,
                  kick_beats: Set[int],
                  instrument: str,
                  seed: int,
                  ticks_per_beat: int = 480,
                  snare_beats: Set[int] = None) -> List[NoteEvent]:
    """Erzeugt einen Riff als Liste von NoteEvent."""
    rng = random.Random(seed)

    # 1. Tonhöhen-Kette aus MODES bauen
    scale = MODES[mode]
    root_midi = note_name_to_midi(root)

    stay_w = genre["stay_weight"]
    step_w = genre["step_weight"]
    leap_w = genre["leap_weight"]

    states = [root_midi + interval for interval in scale]

    # charakteristische Stufen laden
    mode_data = load_mode(mode)
    characteristic = mode_data["characteristic"]
    characteristic_pitches = [root_midi + interval for interval in characteristic]
    boost = mode_data["boost"]
    stay_on_char = mode_data["stay_on_characteristic"]
    return_to_root = mode_data["return_to_root"]
    # Kadenz-Anlauf: modusspezifische Stufe, die zum Grundton zurückführt
    cadence_lead = root_midi + scale[mode_data["cadence_degrees"][0]]

    weights = _build_weights(states, root_midi, characteristic_pitches,
                              stay_w, step_w, leap_w,
                              stay_on_char, boost, return_to_root)

    chain = MarkovChain(states, weights, temperature=0.0)

    # 2. Vokabular einschränken
    vocab_size = genre["vocabulary_size"]
    # mindestens Grundton + eine charakteristische Stufe
    min_vocab = 2
    if vocab_size < min_vocab:
        vocab_size = min_vocab

    allowed = {root_midi, cadence_lead}
    # deterministisch eine charakteristische Stufe wählen (Variablen oben geladen)
    chosen_char = rng.choice(characteristic_pitches)
    allowed.add(chosen_char)

    # restliche Kandidaten
    candidates = [n for n in states if n not in allowed]
    rng.shuffle(candidates)
    remaining = vocab_size - len(allowed)
    for n in candidates[:remaining]:
        allowed.add(n)
    chain = chain.restrict(allowed)

    # Harmonie-Einstellungen für die Motiv-Erzeugung
    harmony_settings = {
        "progression": genre.get("progression", [0]),
        "chord_boost": genre.get("chord_boost", 3.0),
        "cadence_lead": cadence_lead,
        "cadence_boost": genre.get("cadence_boost", 50.0),
        "cadence_cell": genre.get("cadence_cell", "sustain"),
        "pitch_accent_coupling": genre.get("pitch_accent_coupling", 0.0),
        "contour_bias": genre.get("contour_bias", 0.0),
        "chord_qualities": genre.get("chord_qualities", {}),
    }

    # 3. Motiv erzeugen
    motif_bars = genre["motif_bars"]
    motif_events = _generate_motif(
        chain=chain,
        root_midi=root_midi,
        bars=motif_bars,
        genre=genre,
        kick_beats=kick_beats,
        rng=rng,
        ticks_per_beat=ticks_per_beat,
        scale=scale,
        initial_pitch=chosen_char,
        snare_beats=snare_beats,
        harmony=harmony_settings,
    )

    # 3b. Jitter auf das Motiv anwenden (nur einmal, vor dem Kopieren)
    motif_events = _apply_jitter(motif_events, genre, rng)

    # 3c. Voicing auf das Motiv anwenden (vor dem Kopieren)
    motif_events = _apply_voicing(motif_events, genre, scale, root_midi, rng, instrument)

    # 4. Motiv wiederholen bis bars gefüllt
    events = []
    for bar_start in range(0, bars, motif_bars):
        offset = bar_start * 4 * ticks_per_beat   # Verschiebung in Ticks
        if bar_start + motif_bars < bars:
            # Normale Wiederholung: verschiebe alle Events
            for ev in motif_events:
                events.append(NoteEvent(
                    start=ev.start + offset,
                    duration=ev.duration,
                    pitch=ev.pitch,
                    velocity=ev.velocity
                ))
        else:
            # Letzte Wiederholung – evtl. variieren
            if rng.random() < genre["variation_prob"]:
                last_bar_events = _generate_motif(
                    chain=chain,
                    root_midi=root_midi,
                    bars=motif_bars,
                    genre=genre,
                    kick_beats=kick_beats,
                    rng=rng,
                    ticks_per_beat=ticks_per_beat,
                    scale=scale,
                    initial_pitch=chosen_char,
                    snare_beats=snare_beats,
                    harmony=harmony_settings,
                )
                # Jitter auch auf das variierte Motiv anwenden
                last_bar_events = _apply_jitter(last_bar_events, genre, rng)
                # Voicing auch auf das variierte Motiv anwenden
                last_bar_events = _apply_voicing(last_bar_events, genre, scale, root_midi, rng, instrument)
                for ev in last_bar_events:
                    events.append(NoteEvent(
                        start=ev.start + offset,
                        duration=ev.duration,
                        pitch=ev.pitch,
                        velocity=ev.velocity
                    ))
            else:
                # Keine Variation: gleiches Motiv, aber verschoben
                for ev in motif_events:
                    events.append(NoteEvent(
                        start=ev.start + offset,
                        duration=ev.duration,
                        pitch=ev.pitch,
                        velocity=ev.velocity
                    ))

    # 5b. Motive an die Akkord-Qualitäten angleichen: In Takten, deren
    # Stufe eine chord_quality hat (im Blues alle drei Hauptstufen), wandert
    # jede Motiv-Tonhöhe zum nächsten Akkordton (Gleichstand abwärts) –
    # die klassische Blues-Bewegung C# -> C, G -> G#. Die Gitarre spielt in
    # diesen Takten nur Akkordtöne und reibt daher nie gegen die Keys
    # (Akkordtöne liegen untereinander >= 2 Halbtöne auseinander).
    # Ohne chord_qualities (alle anderen Genres) unverändert (neutral).
    events = _snap_quality_bars(
        events, genre.get("progression", [0]), scale, root_midi,
        genre.get("chord_qualities", {}), ticks_per_beat)

    # 6. Tonhöhen in Instrumentenumfang falten
    # Grundtöne in den Grundtonbereich, Quinten in den Notenbereich
    low, high = genre["note_range"]
    events = [
        NoteEvent(
            start=ev.start,
            duration=ev.duration,
            pitch=clamp_to_range([ev.pitch], low, high)[0],
            velocity=ev.velocity,
        )
        for ev in events
    ]

    # 7. Events auf die Track-Länge begrenzen (Timing-Jitter darf nicht hinausragen)
    total_ticks = bars * 4 * ticks_per_beat
    clamped = []
    for ev in events:
        start = min(ev.start, total_ticks - 1)
        duration = min(ev.duration, max(1, total_ticks - start))
        clamped.append(NoteEvent(start=start, duration=duration,
                                 pitch=ev.pitch, velocity=ev.velocity))
    return clamped


def _snap_quality_bars(events, progression, scale, root_midi,
                       qualities, ticks_per_beat):
    """Gleicht Motive in Takten mit chord_quality an den Akkord an.

    Regel: Hat die Stufe des Takts eine Qualität (z.B. dom7), wird jede
    Tonhöhe, deren Tonhöhenklasse kein Akkordton ist, zum nächsten
    Akkordton geführt (zirkulärer Halbtonabstand, Gleichstand abwärts).
    Deterministische reine Funktion – kein Zufall.
    """
    if not qualities:
        return events
    snapped = []
    for ev in events:
        bar = ev.start // (4 * ticks_per_beat)
        degree = harmony_mod.progression_degree(progression, bar)
        if degree not in qualities:
            snapped.append(ev)
            continue
        chord_pcs = {t % 12 for t in harmony_mod.chord_tones(
            scale, degree, root_midi, qualities)}
        pc = ev.pitch % 12
        if pc in chord_pcs:
            snapped.append(ev)
            continue
        # nächster Akkordton: kleinster zirkulärer Abstand, Gleichstand abwärts
        best_delta = None
        best_dist = None
        best_is_down = False
        for c in chord_pcs:
            up = (c - pc) % 12
            down = -((pc - c) % 12)
            dist = min(up, -down)
            delta = up if up <= -down else down
            is_down = delta < 0
            if (best_delta is None or dist < best_dist
                    or (dist == best_dist and is_down and not best_is_down)):
                best_delta, best_dist, best_is_down = delta, dist, is_down
        snapped.append(NoteEvent(
            start=ev.start, duration=ev.duration,
            pitch=ev.pitch + best_delta, velocity=ev.velocity))
    return snapped


def _snap_pitch(states, pitch):
    """Führt eine Tonhöhe in die Zustandsmenge einer Kette zurück.

    Nötig, wenn der letzte Anschlag ein taktweiser Akkordton außerhalb
    des Vokabulars war (z.B. G# über der V7) und die nächste Kette diesen
    Zustand nicht mehr kennt: Auflösung in den nächstgelegenen Zustand
    (deterministisch, bei Gleichstand der tiefere).
    """
    if pitch in states:
        return pitch
    return min(states, key=lambda s: (abs(s - pitch), s))


def _generate_motif(chain, root_midi, bars, genre, kick_beats,
                    rng, ticks_per_beat, scale, initial_pitch=None,
                    snare_beats=None, harmony=None):
    events = []
    current_pitch = initial_pitch if initial_pitch is not None else root_midi
    prev_pitch = None
    contour_bias = harmony.get("contour_bias", 0.0)
    for bar in range(bars):
        # Akkordtöne des Takts: Melodie wird auf den aktuellen Akkord ausgerichtet
        degree = harmony_mod.progression_degree(harmony["progression"], bar)
        qualities = harmony.get("chord_qualities", {})
        chord_pitches = harmony_mod.chord_tones(scale, degree, root_midi,
                                                qualities)
        chord_set = set(chord_pitches)

        # Akkordtöne außerhalb des Vokabulars (chromatische Septimen/Terzen,
        # aber auch herausgefallene Skalentöne) werden pro Takt erreichbar:
        # Sprung hin (leap x chord_boost), Schritt zurück (step). Damit kann
        # die Melodie z.B. über der V7 die große Terz G# treffen, statt
        # gegen das G der Keys zu reiben.
        extension = [p for p in chord_pitches if p not in set(chain.states)]
        bar_base = chain.with_chord_extension(
            extension, genre["leap_weight"], genre["step_weight"])

        # Rhythmus-Tonhöhen-Kopplung: betonte Anschläge (down) ziehen
        # Akkordtöne/Grundton an, unbetonte (up) ziehen Durchgangstöne
        # (Nicht-Akkordtöne) an. So sagt der Akzent etwas über die Tonhöhe aus.
        coupling = harmony.get("pitch_accent_coupling", 0.0)
        bar_chain_down = bar_base.with_chord_boost(chord_set, harmony["chord_boost"])
        bar_chain_up = _couple_chain(bar_base, chord_set, coupling,
                                     harmony["chord_boost"], 4.0)

        # Variable Schrittweite: Zellen mit expliziter Notenlaenge (hold2/hold4)
        # belegen mehrere Schlaee; der Loop rueckt um deren Umfang weiter.
        beat = 0
        while beat < 4:
            beat_index = bar * 4 + beat
            is_cadence = (beat == 3 and bar == bars - 1)

            if is_cadence:
                # Kadenz: fester Anlauf-Ton, damit die Wiederholung als Rückkehr wirkt
                cell_name = harmony["cadence_cell"]
            elif beat_index in kick_beats:
                cell_weights = genre["cells_on_kick"]
            elif snare_beats and beat_index in snare_beats:
                cell_weights = genre.get("cells_on_snare", genre["cells_off_kick"])
            else:
                cell_weights = genre["cells_off_kick"]
            if not is_cadence:
                # Taktgrenzen-Filter: Nur Zellen, deren Umfang in den Takt passt
                # (keine Noten ueber die Taktgrenze - sonst kollidiert eine
                # Haltenote beim Kopieren mit sich selbst).
                fitted = {k: v for k, v in cell_weights.items()
                          if beat + cell_span(k) <= 4
                          and (cell_span(k) == 1 or beat in (0, 2))}
                if fitted:
                    cell_weights = fitted
                cell_name = _weighted_choice(cell_weights, rng)

            span = cell_span(cell_name)
            beat_start = (bar * 4 + beat) * ticks_per_beat
            cell_evs = cell_events(cell_name, beat_start, ticks_per_beat,
                                   genre["note_len_ratio"])
            # Betonungsprofil: Schlag 1 und 3 akzentuiert, 2 und 4 leichter
            beat_velocity = genre.get("beat_velocity", [1.0, 1.0, 1.0, 1.0])
            for start, duration, stroke in cell_evs:
                # Tonhöhe pro Anschlag, gekoppelt an den Betonungs-Typ
                if (genre["root_on_downbeat"] and beat == 0
                        and stroke == "down" and start == beat_start):
                    pitch = root_midi
                    prev_pitch = None  # Taktbeginn setzt die Kontur zurück
                elif is_cadence:
                    cadence_chain = chain.with_chord_boost(
                        {harmony["cadence_lead"]}, harmony["cadence_boost"])
                    current_pitch = _snap_pitch(cadence_chain.states, current_pitch)
                    pitch = cadence_chain.next(current_pitch, rng)
                    prev_pitch = current_pitch
                    current_pitch = pitch
                else:
                    chain_use = bar_chain_down if stroke == "down" else bar_chain_up
                    # Kontur-Bigramm: Richtung des letzten Schritts moduliert
                    # die nächste Tonwahl (Bögen/Läufe statt isolierter Sprünge).
                    if contour_bias != 0.0 and prev_pitch is not None:
                        direction = (1 if current_pitch > prev_pitch
                                     else (-1 if current_pitch < prev_pitch else 0))
                        chain_use = chain_use.with_contour(direction, contour_bias)
                    current_pitch = _snap_pitch(chain_use.states, current_pitch)
                    pitch = chain_use.next(current_pitch, rng)
                    prev_pitch = current_pitch
                    current_pitch = pitch

                velocity = int(round(genre["velocity"][stroke] * beat_velocity[beat]))
                events.append(NoteEvent(
                    start=start,
                    duration=duration,
                    pitch=pitch,
                    velocity=velocity,
                ))

            beat += span
    return events


def _weighted_choice(weights, rng):
    total = sum(weights.values())
    r = rng.random() * total
    cumulative = 0.0
    for name, w in weights.items():
        cumulative += w
        if r <= cumulative:
            return name
    return list(weights.keys())[-1]


def _apply_voicing(events, genre, scale, root_midi, rng, instrument):
    root_low, root_high = genre["root_range"]
    note_low, note_high = genre["note_range"]
    result = []
    for ev in events:
        root = clamp_to_range([ev.pitch], root_low, root_high)[0]
        result.append(NoteEvent(
            start=ev.start, duration=ev.duration,
            pitch=root, velocity=ev.velocity))
        if rng.random() < genre["powerchord_prob"]:
            fifth = root + 7
            if (fifth - root_midi) % 12 in scale and fifth <= note_high:
                result.append(NoteEvent(
                    start=ev.start, duration=ev.duration,
                    pitch=fifth, velocity=ev.velocity))
    return result


def _apply_jitter(events, genre, rng):
    result = []
    for ev in events:
        vel_jitter = rng.randint(-genre["velocity_jitter"], genre["velocity_jitter"])
        vel = max(1, min(127, ev.velocity + vel_jitter))
        time_jitter = rng.randint(-genre["timing_jitter_ticks"], genre["timing_jitter_ticks"])
        start = max(0, ev.start + time_jitter)
        result.append(NoteEvent(
            start=start,
            duration=ev.duration,
            pitch=ev.pitch,
            velocity=vel,
        ))
    # Nach Start sortieren
    result.sort(key=lambda e: e.start)
    # Überlappungen bei gleicher Tonhöhe auflösen
    for i in range(len(result) - 1):
        cur = result[i]
        nxt = result[i + 1]
        if cur.pitch == nxt.pitch:
            # Dauer des früheren so kürzen, dass sie spätestens beim Start des nächsten endet
            max_duration = nxt.start - cur.start
            if max_duration < 1:
                max_duration = 1
            if cur.duration > max_duration:
                # Ersetze cur durch ein neues NoteEvent mit gekürzter Dauer
                result[i] = NoteEvent(
                    start=cur.start,
                    duration=max_duration,
                    pitch=cur.pitch,
                    velocity=cur.velocity,
                )
    return result
