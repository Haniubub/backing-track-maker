"""Generates original drum grooves from YAML specifications.

This makes the catalog extensible at will and keeps the engine independent of
third-party patterns (licensing, see docs/LICENSING.md).
Every groove is exactly 1 bar, 4/4.
"""
import os

import mido

MIDI_NOTES = {
    "kick": 36, "snare": 38, "hihat": 42, "pedal_hihat": 44,
    "open_hihat": 46, "crash": 49, "ride": 51, "ride_bell": 57,
}


def _positions(step):
    """Positions 0, step, 2*step, ... up to below 4 (beats in the bar)."""
    out = []
    p = 0.0
    while p < 4.0 - 1e-9:
        out.append(round(p, 6))
        p += step
    return out


def _accent_velocity(base, accent_spec, pos):
    if not accent_spec:
        return base
    accent_vel = accent_spec.get("velocity", base + 10)
    if pos in accent_spec.get("at", []):
        return accent_vel
    return base


def build_groove(spec: dict, output_path: str, tpb: int = 480):
    """Creates a one-bar MIDI file from the specification.

    spec example:
        kick: [0, 2.5]
        snare: [1, 3]
        hihat: {step: 0.5, velocity: 95, accent: {at: [0, 2], velocity: 110}}
        ride:  {step: 1.0, velocity: 85}
        crash: [0]
    """
    events = []  # (start_ticks, note, velocity, duration_ticks)

    def add(pos, note, vel, dur_beats=0.45):
        start = int(round(pos * tpb))
        dur = int(round(dur_beats * tpb))
        events.append((start, note, vel, dur))

    for part in ("kick", "snare", "crash"):
        positions = spec.get(part, [])
        note = MIDI_NOTES[part]
        vel = spec.get(f"{part}_velocity", 110 if part != "crash" else 105)
        dur = 0.9 if part == "crash" else 0.45
        for pos in positions:
            add(pos, note, vel, dur)

    for part in ("hihat", "ride"):
        cfg = spec.get(part)
        if not cfg:
            continue
        note = MIDI_NOTES[part]
        base = cfg.get("velocity", 90)
        accent = cfg.get("accent")
        for pos in _positions(cfg["step"]):
            add(pos, note, _accent_velocity(base, accent, pos), 0.45)

    mid = mido.MidiFile(type=1, ticks_per_beat=tpb)
    track = mido.MidiTrack()
    mid.tracks.append(track)

    # sort on/off events by absolute time (overlapping notes allowed)
    raw = []
    for start, note, vel, dur in events:
        raw.append((start, "on", note, vel))
        raw.append((start + dur, "off", note, vel))
    raw.sort(key=lambda e: e[0])

    prev = 0
    for t, kind, note, vel in raw:
        delta = max(0, t - prev)
        if kind == "on":
            track.append(mido.Message("note_on", note=note, velocity=vel, time=delta))
        else:
            track.append(mido.Message("note_off", note=note, velocity=vel, time=delta))
        prev = t

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    mid.save(output_path)
    return output_path


def fill_events(rng, tpb: int = 480):
    """Events of a fill: 16th roll across beats 2 and 3 (eight sixteenths).

    Deterministic via rng. The groove stays on beats 0-1 (the
    caller only clears beats 2-3) – the fill builds up, it takes nothing away.
    No separate crash and no kick/snare; velocity rising 90 -> 120.
    """
    snare = 38
    toms = [41, 45, 48]  # Floor/Mid/High Tom
    events = []  # (start_ticks, note, velocity, dur_ticks)

    seq = toms + [snare]
    rng.shuffle(seq)
    # eight sixteenths across beats 2.0..3.75
    for i in range(8):
        pos = 2.0 + i * 0.25
        vel = int(round(90 + i * (30.0 / 7.0)))  # 90 -> 120
        start = int(round(pos * tpb))
        dur = int(round(0.2 * tpb))
        note = seq[i % len(seq)]
        events.append((start, note, vel, dur))
    return events


def crash_accent_event(bar: int, tpb: int = 480):
    """Crash on the downbeat, every 4 bars (phrase marker)."""
    if bar % 4 != 0:
        return None
    return (bar * 4 * tpb, 49, 105, int(0.9 * tpb))


def build_all(specs_path: str, out_dir: str):
    """Generates all grooves from a YAML spec file into out_dir."""
    import yaml

    with open(specs_path, "r", encoding="utf-8") as f:
        specs = yaml.safe_load(f)
    written = []
    for name, spec in specs.items():
        path = os.path.join(out_dir, f"{name}.mid")
        build_groove(spec, path)
        written.append(path)
    return written


if __name__ == "__main__":
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    specs = os.path.join(PROJECT_ROOT, "config", "grooves.yaml")
    out = os.path.join(PROJECT_ROOT, "grooves")
    for p in build_all(specs, out):
        print(f"built {p}")
