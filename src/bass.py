from typing import List
from .model import NoteEvent
from .theory import clamp_to_range


def derive_bass(gtr_events: List[NoteEvent],
                bass_low: int,
                bass_high: int,
                follow: str = "exact",
                velocity_scale: float = 0.9,
                ticks_per_beat: int = 480) -> List[NoteEvent]:
    """Derives bass events from the guitar riff.

    The bass doubles the guitar's root notes an octave lower.
    Fifths from power chords are discarded.

    follow="exact": every root stroke of the guitar
    follow="beat":  only the first stroke per beat, lasting until the
                    next bass event or the end of the beat

    Pure function, no rng.
    """
    # Group events by start time
    groups = {}
    for ev in gtr_events:
        start = ev.start
        if start not in groups:
            groups[start] = []
        groups[start].append(ev)

    # Determine the root (lowest pitch) for each group
    root_events = []  # (start, root_pitch, velocity, duration)
    for start in sorted(groups.keys()):
        evs = groups[start]
        # lowest pitch
        root_pitch = min(ev.pitch for ev in evs)
        # matching event (the one with this pitch)
        root_ev = next(ev for ev in evs if ev.pitch == root_pitch)
        root_events.append((start, root_pitch, root_ev.velocity, root_ev.duration))

    if follow == "exact":
        bass_events = []
        for start, root_pitch, velocity, duration in root_events:
            bass_pitch = clamp_to_range([root_pitch - 12], bass_low, bass_high)[0]
            bass_vel = int(velocity * velocity_scale)
            bass_vel = max(1, min(127, bass_vel))
            bass_events.append(NoteEvent(
                start=start,
                duration=duration,
                pitch=bass_pitch,
                velocity=bass_vel,
            ))
        return bass_events

    elif follow == "beat":
        # Group by beat (beat index)
        beat_groups = {}
        for start, root_pitch, velocity, duration in root_events:
            beat = start // ticks_per_beat
            if beat not in beat_groups:
                beat_groups[beat] = []
            beat_groups[beat].append((start, root_pitch, velocity, duration))

        bass_events = []
        for beat in sorted(beat_groups.keys()):
            # earliest start within this beat
            entries = beat_groups[beat]
            entries.sort(key=lambda x: x[0])
            start, root_pitch, velocity, duration = entries[0]
            bass_pitch = clamp_to_range([root_pitch - 12], bass_low, bass_high)[0]
            bass_vel = int(velocity * velocity_scale)
            bass_vel = max(1, min(127, bass_vel))
            # duration until the end of the beat
            beat_end = (beat + 1) * ticks_per_beat
            bass_duration = beat_end - start
            bass_events.append(NoteEvent(
                start=start,
                duration=bass_duration,
                pitch=bass_pitch,
                velocity=bass_vel,
            ))
        return bass_events

    else:
        raise ValueError(f"Unknown follow mode: {follow}")
