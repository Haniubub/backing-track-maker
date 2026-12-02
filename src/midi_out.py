import os
import math
import copy
import random

import mido

from .groove_builder import fill_events, crash_accent_event

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ensure_dir(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)


def write_events(path, events, channel, bpm, ticks_per_beat=480, time_offset=0):
    """Serializes a list of NoteEvent as a type-1 MIDI file."""
    mid = mido.MidiFile(type=1, ticks_per_beat=ticks_per_beat)

    tempo_track = mido.MidiTrack()
    mid.tracks.append(tempo_track)
    tempo_track.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm), time=0))
    tempo_track.append(mido.MetaMessage('time_signature', numerator=4, denominator=4, time=0))

    note_track = mido.MidiTrack()
    mid.tracks.append(note_track)

    ch = channel - 1  # mido uses 0-based channels

    # Sort events by start time
    events_sorted = sorted(events, key=lambda e: e.start)

    # Write on/off events by absolute time – simultaneous notes too
    # (e.g. power chords) must stay exactly positioned, otherwise
    # all following times drift later.
    raw = []
    for ev in events_sorted:
        start = ev.start + time_offset
        raw.append((start, "on", ev.pitch, ev.velocity))
        raw.append((start + ev.duration, "off", ev.pitch, ev.velocity))
    raw.sort(key=lambda e: e[0])

    prev = 0
    for t, kind, note, vel in raw:
        delta = max(0, t - prev)
        if kind == "on":
            note_track.append(mido.Message('note_on', note=note, velocity=vel, channel=ch, time=delta))
        else:
            note_track.append(mido.Message('note_off', note=note, velocity=vel, channel=ch, time=delta))
        prev = t

    _ensure_dir(path)
    mid.save(path)


def _groove_segment_events(groove_path, target_bars):
    """Collects all playable events of a groove, normalized to start at 0,
    and repeats them until at least target_bars bars are covered.

    Returns: (events: List[(abs_time, msg)], ticks_per_beat)
    """
    src = mido.MidiFile(groove_path)
    tpb = src.ticks_per_beat or 480
    bar = 4 * tpb
    target = target_bars * bar

    all_events = []  # list of (abs_time, msg)
    for st in src.tracks:
        abs_time = 0
        for m in st:
            abs_time += m.time
            if m.is_meta and m.type in ('set_tempo', 'end_of_track'):
                continue
            all_events.append((abs_time, m))

    if not all_events:
        raise ValueError(f"Groove file {groove_path} contains no playable events")

    # First note_on time (across all tracks)
    first_note_time = None
    for abs_time, m in all_events:
        if m.type == 'note_on' and m.velocity > 0:
            first_note_time = abs_time
            break
    if first_note_time is None:
        first_note_time = 0

    # Shift so the first note starts at time 0
    shifted_events = [(abs_time - first_note_time, m) for abs_time, m in all_events]

    # Groove length in whole bars, measured from the last note onset.
    # A note-off that rings past the bar line (e.g. the last
    # 16th hi-hat) must not stretch a one-bar groove to two bars.
    last_onset = max((abs_time for abs_time, m in shifted_events
                      if m.type == 'note_on' and m.velocity > 0), default=0)
    loop = (last_onset // bar + 1) * bar
    reps = math.ceil(target / loop)

    events = []
    for rep in range(reps):
        offset = rep * loop
        for abs_time, m in shifted_events:
            events.append((max(0, offset + abs_time), copy.deepcopy(m)))
    events.sort(key=lambda e: e[0])
    return events, tpb


def _build_groove_events(segments, rng, fill=None, ring_out=None):
    """Builds all drum events: groove loops + crash accents + fills + ring-out.

    Pure function (no file I/O), so it is directly and quickly testable.
    fill: dict with "every" (period length in bars, within the section)
          and "at_section_end" (bool). The fill replaces ONLY beats 2-3 of a
          bar; beats 0-1 of the groove stay (the fill builds up).
    ring_out: dict with "bars" – in the last segment the groove stops before the
          ring-out bars, a single crash sits on the "one".
    Returns: (events: List[(abs_time, msg)], ticks_per_beat)
    """
    if rng is None:
        rng = random.Random(0)
    fill = fill or {}
    ring_out = ring_out or {}
    all_events = []
    tpb = 480
    cursor = 0
    n = len(segments)
    for idx, (groove_path, bars) in enumerate(segments):
        is_last = (idx == n - 1)
        ring_out_bars = ring_out.get("bars", 0) if is_last else 0
        groove_bars = max(0, bars - ring_out_bars)

        seg_events, seg_tpb = _groove_segment_events(groove_path, groove_bars)
        tpb = seg_tpb
        bar_ticks = 4 * tpb

        # Determine fill bars within the section (counts afresh per section)
        fill_bars = set()
        every = fill.get("every")
        if every:
            fill_bars.update(bar for bar in range(every - 1, groove_bars, every))
        if fill.get("at_section_end", True):
            if not is_last:
                fill_bars.add(groove_bars - 1)   # transition to the next section
            elif ring_out_bars:
                # Ending fill: the last outro_fill_bars bars before the ring-out
                # (emphasis instead of pulling back, metal convention) - possibly double length.
                nfill = fill.get("outro_fill_bars", 1)
                for k in range(1, max(1, nfill) + 1):
                    if groove_bars - k >= 0:
                        fill_bars.add(groove_bars - k)

        # Groove events: in fill bars keep only beats 0-1 (clear beats 2-3)
        for abs_time, m in seg_events:
            t = cursor + abs_time
            bar = (t - cursor) // bar_ticks
            if bar in fill_bars:
                beat = ((t - cursor) % bar_ticks) / tpb
                if beat >= 2.0:
                    continue
            all_events.append((t, m))

        # Crash accent every 4 bars - ONLY if the groove does not crash there
        # itself (otherwise a double crash: groove crash: [0] + accent on the same tick).
        groove_crash_ticks = {abs_time for abs_time, m in seg_events
                              if m.type == 'note_on' and m.note == 49}
        for bar in range(groove_bars):
            crash = crash_accent_event(bar, tpb)
            if not crash:
                continue
            start, note, vel, dur = crash
            if start in groove_crash_ticks:
                continue  # the groove crashes there itself -> no second crash
            all_events.append((cursor + start, mido.Message('note_on', note=note, velocity=vel)))
            all_events.append((cursor + start + dur, mido.Message('note_off', note=note, velocity=vel)))

        # Insert the fill: roll across beats 2-3
        for bar in sorted(fill_bars):
            fill_start = cursor + bar * bar_ticks
            for (start, note, vel, dur) in fill_events(rng, tpb):
                all_events.append((fill_start + start, mido.Message('note_on', note=note, velocity=vel)))
                all_events.append((fill_start + start + dur, mido.Message('note_off', note=note, velocity=vel)))

        # Ring-out: one crash on the "one" of the first ring-out bar, then nothing
        if ring_out_bars:
            crash_start = cursor + groove_bars * bar_ticks
            all_events.append((crash_start, mido.Message('note_on', note=49, velocity=110)))
            all_events.append((crash_start + int(0.9 * tpb), mido.Message('note_off', note=49, velocity=110)))

        cursor += bars * bar_ticks
    return all_events, tpb


def _write_groove_segments(segments, output_path, bpm, rng=None, fill=None, ring_out=None):
    """segments: [(groove_path, bars), ...].

    Each segment is repeated to its number of bars and chained,
    with crash accents every 4 bars, fills (periodic per fill["every"]
    within the section + before section changes) and ring-out (ring_out).
    """
    all_events, tpb = _build_groove_events(segments, rng, fill=fill, ring_out=ring_out)

    new = mido.MidiFile(type=1, ticks_per_beat=tpb)
    tempo = mido.MidiTrack()
    tempo.append(mido.MetaMessage('set_tempo',
                 tempo=mido.bpm2tempo(bpm), time=0))
    new.tracks.append(tempo)

    nt = mido.MidiTrack()
    prev = 0
    for t, m in sorted(all_events, key=lambda e: e[0]):
        m.time = max(0, t - prev)
        prev = t
        nt.append(m)
    new.tracks.append(nt)

    _ensure_dir(output_path)
    new.save(output_path)


def write_track_files(track_id, groove_segments, bass_notes, gtr_l_events, gtr_r_events, keys_notes, bpm, seed=None, build_dir=None, fill=None, ring_out=None):
    if build_dir is None:
        build_dir = os.path.join(PROJECT_ROOT, "build", "current")
    os.makedirs(build_dir, exist_ok=True)

    for groove_path, _ in groove_segments:
        if not os.path.isfile(groove_path):
            raise FileNotFoundError(f"Groove file not found: {groove_path}")

    drums_dest = os.path.join(build_dir, "drums.mid")
    # Groove segments of the song structure chained + fills/variation + ring-out
    _write_groove_segments(groove_segments, drums_dest, bpm,
                           rng=random.Random(seed) if seed is not None else None,
                           fill=fill, ring_out=ring_out)

    # Bass and keys via write_events (both with absolute start times)
    write_events(os.path.join(build_dir, "bass.mid"), bass_notes, 2, bpm)
    write_events(os.path.join(build_dir, "keys.mid"), keys_notes, 4, bpm)

    # Guitars via write_events
    write_events(os.path.join(build_dir, "gtr_l.mid"), gtr_l_events, 3, bpm)
    write_events(os.path.join(build_dir, "gtr_r.mid"), gtr_r_events, 3, bpm, time_offset=15)
