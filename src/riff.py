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
    """Builds the transition weights of the pitch chain.

    Rule 0: tritone leaps (exactly 6 semitones) are forbidden -
             they destroy the modal feel (weight is set to 0).
    Rule 1: transitions to characteristic degrees are boosted,
             staying on a characteristic degree is devalued,
             returning to the root from there is boosted.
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
            # Rule 0: forbid tritone leaps
            if i != j and abs(from_note - to_note) == 6:
                w = 0.0
            # Rule 1: characteristic degrees
            if from_note == to_note and from_note in characteristic_pitches:
                w *= stay_on_char
            elif to_note in characteristic_pitches:
                w *= boost
            elif from_note in characteristic_pitches and to_note == root_midi:
                w *= return_to_root
            weights[(from_note, to_note)] = w
    return weights


def _couple_chain(chain, chord_set, coupling, chord_boost, up_boost_max):
    """Chain for one stroke: interpolates between chord-tone emphasis
    (coupling 0.0 = decoupled) and passing-tone emphasis (coupling 1.0 =
    rigid coupling). The rule (down -> chord tone, up -> passing tone) is
    modal and lives here in code; the genre only sets its strength.
    """
    new_weights = {}
    for (frm, to), w in chain.weights.items():
        if frm == to:
            w_base = w
            w_coupled = w
        elif to in chord_set:
            # chord tone: emphasized at coupling 0, neutral at coupling 1
            w_base = w * chord_boost
            w_coupled = w * 1.0
        else:
            # passing tone: neutral at coupling 0, emphasized at coupling 1
            w_base = w * 1.0
            w_coupled = w * up_boost_max
        # linear interpolation of the weights (not of the factors)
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
    """Builds a riff as a list of NoteEvent."""
    rng = random.Random(seed)

    # 1. Build the pitch chain from MODES
    scale = MODES[mode]
    root_midi = note_name_to_midi(root)

    stay_w = genre["stay_weight"]
    step_w = genre["step_weight"]
    leap_w = genre["leap_weight"]

    states = [root_midi + interval for interval in scale]

    # load the characteristic degrees
    mode_data = load_mode(mode)
    characteristic = mode_data["characteristic"]
    characteristic_pitches = [root_midi + interval for interval in characteristic]
    boost = mode_data["boost"]
    stay_on_char = mode_data["stay_on_characteristic"]
    return_to_root = mode_data["return_to_root"]
    # Cadence approach: mode-specific degree that leads back to the root
    cadence_lead = root_midi + scale[mode_data["cadence_degrees"][0]]

    weights = _build_weights(states, root_midi, characteristic_pitches,
                              stay_w, step_w, leap_w,
                              stay_on_char, boost, return_to_root)

    chain = MarkovChain(states, weights, temperature=0.0)

    # 2. Restrict the vocabulary
    vocab_size = genre["vocabulary_size"]
    # at least root + one characteristic degree
    min_vocab = 2
    if vocab_size < min_vocab:
        vocab_size = min_vocab

    allowed = {root_midi, cadence_lead}
    # pick one characteristic degree deterministically (variables loaded above)
    chosen_char = rng.choice(characteristic_pitches)
    allowed.add(chosen_char)

    # remaining candidates
    candidates = [n for n in states if n not in allowed]
    rng.shuffle(candidates)
    remaining = vocab_size - len(allowed)
    for n in candidates[:remaining]:
        allowed.add(n)
    chain = chain.restrict(allowed)

    # Harmony settings for motif generation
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

    # 3. Generate the motif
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

    # 3b. Apply jitter to the motif (only once, before copying)
    motif_events = _apply_jitter(motif_events, genre, rng)

    # 3c. Apply voicing to the motif (before copying)
    motif_events = _apply_voicing(motif_events, genre, scale, root_midi, rng, instrument)

    # 4. Repeat the motif until the bars are filled
    events = []
    for bar_start in range(0, bars, motif_bars):
        offset = bar_start * 4 * ticks_per_beat   # shift in ticks
        if bar_start + motif_bars < bars:
            # Normal repetition: shift all events
            for ev in motif_events:
                events.append(NoteEvent(
                    start=ev.start + offset,
                    duration=ev.duration,
                    pitch=ev.pitch,
                    velocity=ev.velocity
                ))
        else:
            # Last repetition – possibly varied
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
                # Apply jitter to the varied motif as well
                last_bar_events = _apply_jitter(last_bar_events, genre, rng)
                # Apply voicing to the varied motif as well
                last_bar_events = _apply_voicing(last_bar_events, genre, scale, root_midi, rng, instrument)
                for ev in last_bar_events:
                    events.append(NoteEvent(
                        start=ev.start + offset,
                        duration=ev.duration,
                        pitch=ev.pitch,
                        velocity=ev.velocity
                    ))
            else:
                # No variation: same motif, just shifted
                for ev in motif_events:
                    events.append(NoteEvent(
                        start=ev.start + offset,
                        duration=ev.duration,
                        pitch=ev.pitch,
                        velocity=ev.velocity
                    ))

    # 5b. Align motifs with the chord qualities: in bars whose
    # degree has a chord_quality (all three primary degrees in the blues),
    # every motif pitch moves to the nearest chord tone (ties go down) –
    # the classic blues movement C# -> C, G -> G#. In these bars the guitar
    # plays only chord tones and therefore never rubs against the keys
    # (chord tones are >= 2 semitones apart from each other).
    # Without chord_qualities (all other genres) unchanged (neutral).
    events = _snap_quality_bars(
        events, genre.get("progression", [0]), scale, root_midi,
        genre.get("chord_qualities", {}), ticks_per_beat)

    # 6. Fold pitches into the instrument range
    # roots into the root range, fifths into the note range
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

    # 7. Limit events to the track length (timing jitter must not stick out)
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
    """Aligns motifs in bars with a chord_quality to the chord.

    Rule: if the bar's degree has a quality (e.g. dom7), every
    pitch whose pitch class is not a chord tone is moved to the nearest
    chord tone (circular semitone distance, ties go down).
    Deterministic pure function – no randomness.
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
        # nearest chord tone: smallest circular distance, ties go down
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
    """Brings a pitch back into the state set of a chain.

    Needed when the last stroke was a per-bar chord tone outside
    the vocabulary (e.g. G# over the V7) and the next chain no longer knows
    this state: resolve to the nearest state
    (deterministic, the lower one on a tie).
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
        # Chord tones of the bar: the melody is aligned with the current chord
        degree = harmony_mod.progression_degree(harmony["progression"], bar)
        qualities = harmony.get("chord_qualities", {})
        chord_pitches = harmony_mod.chord_tones(scale, degree, root_midi,
                                                qualities)
        chord_set = set(chord_pitches)

        # Chord tones outside the vocabulary (chromatic sevenths/thirds,
        # but also scale tones that dropped out) become reachable per bar:
        # leap there (leap x chord_boost), step back (step). This lets
        # the melody hit the major third G# over the V7, for example, instead
        # of rubbing against the G of the keys.
        extension = [p for p in chord_pitches if p not in set(chain.states)]
        bar_base = chain.with_chord_extension(
            extension, genre["leap_weight"], genre["step_weight"])

        # Rhythm-pitch coupling: accented strokes (down) pull toward
        # chord tones/root, unaccented ones (up) pull toward passing tones
        # (non-chord tones). That way the accent says something about the pitch.
        coupling = harmony.get("pitch_accent_coupling", 0.0)
        bar_chain_down = bar_base.with_chord_boost(chord_set, harmony["chord_boost"])
        bar_chain_up = _couple_chain(bar_base, chord_set, coupling,
                                     harmony["chord_boost"], 4.0)

        # Variable step size: cells with an explicit note length (hold2/hold4)
        # occupy several beats; the loop advances by their span.
        beat = 0
        while beat < 4:
            beat_index = bar * 4 + beat
            is_cadence = (beat == 3 and bar == bars - 1)

            if is_cadence:
                # Cadence: fixed approach note so that the repetition feels like a return
                cell_name = harmony["cadence_cell"]
            elif beat_index in kick_beats:
                cell_weights = genre["cells_on_kick"]
            elif snare_beats and beat_index in snare_beats:
                cell_weights = genre.get("cells_on_snare", genre["cells_off_kick"])
            else:
                cell_weights = genre["cells_off_kick"]
            if not is_cadence:
                # Bar-boundary filter: only cells whose span fits in the bar
                # (no notes across the bar line - otherwise a held note
                # collides with itself when copied).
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
            # Accent profile: beats 1 and 3 accented, 2 and 4 lighter
            beat_velocity = genre.get("beat_velocity", [1.0, 1.0, 1.0, 1.0])
            for start, duration, stroke in cell_evs:
                # Pitch per stroke, coupled to the accent type
                if (genre["root_on_downbeat"] and beat == 0
                        and stroke == "down" and start == beat_start):
                    pitch = root_midi
                    prev_pitch = None  # the start of a bar resets the contour
                elif is_cadence:
                    cadence_chain = chain.with_chord_boost(
                        {harmony["cadence_lead"]}, harmony["cadence_boost"])
                    current_pitch = _snap_pitch(cadence_chain.states, current_pitch)
                    pitch = cadence_chain.next(current_pitch, rng)
                    prev_pitch = current_pitch
                    current_pitch = pitch
                else:
                    chain_use = bar_chain_down if stroke == "down" else bar_chain_up
                    # Contour bigram: the direction of the last step modulates
                    # the next pitch choice (arches/runs instead of isolated leaps).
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
    # Sort by start
    result.sort(key=lambda e: e.start)
    # Resolve overlaps at the same pitch
    for i in range(len(result) - 1):
        cur = result[i]
        nxt = result[i + 1]
        if cur.pitch == nxt.pitch:
            # Shorten the earlier one so that it ends at the latest when the next one starts
            max_duration = nxt.start - cur.start
            if max_duration < 1:
                max_duration = 1
            if cur.duration > max_duration:
                # Replace cur with a new NoteEvent with the shortened duration
                result[i] = NoteEvent(
                    start=cur.start,
                    duration=max_duration,
                    pitch=cur.pitch,
                    velocity=cur.velocity,
                )
    return result
