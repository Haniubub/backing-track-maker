import json
import os

import yaml

from . import midi_out
from . import render
from . import master
from . import genres
from . import arrange

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_args(argv):
    """Separates genre filters from options.

    Returns: (filters, seed_override, ending). Genre filters are substrings
    (e.g. "blues"), --seed N overrides the test case seed (a different
    interpretation), --ending taper|fill selects the ending convention
    (thinning out vs. double fill) for an A/B listening test.
    """
    filters = []
    seed_override = None
    ending = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--seed":
            if i + 1 >= len(argv):
                raise SystemExit("--seed needs a value, e.g. --seed 55")
            seed_override = int(argv[i + 1])
            i += 2
        elif a.startswith("--seed="):
            seed_override = int(a.split("=", 1)[1])
            i += 1
        elif a == "--ending":
            if i + 1 >= len(argv):
                raise SystemExit("--ending needs taper or fill")
            ending = argv[i + 1]
            if ending not in ("taper", "fill"):
                raise SystemExit("--ending must be 'taper' or 'fill'")
            i += 2
        else:
            filters.append(a)
            i += 1
    return filters, seed_override, ending


def select_cases(cases, filters):
    """Filters test cases by genre substrings (quick single listening test).

    Without filters: all cases (production run). With filters: only cases
    whose genre contains one of the filters (e.g. "blues" matches
    blues_rock and blues_shuffle).
    """
    if not filters:
        return cases
    return [c for c in cases if any(f in c.get("genre", "") for f in filters)]


def main():
    import sys
    filters, seed_override, ending = parse_args(sys.argv[1:])
    config_path = os.path.join(PROJECT_ROOT, "config", "test_cases.yaml")
    with open(config_path, "r", encoding="utf-8") as f:
        cases = yaml.safe_load(f)

    all_cases = cases
    cases = select_cases(cases, filters)
    if filters and not cases:
        available = sorted({c.get("genre", "?") for c in all_cases})
        raise SystemExit(
            f"No case matches {filters} – available genres: {', '.join(available)}")
    if filters:
        msg = f"Filter {filters}: {len(cases)} case(s) -> {[c.get('genre') for c in cases]}"
        if seed_override is not None:
            msg += f" (Seed-Override {seed_override})"
        print(msg)

    catalog = []
    for case in cases:
        root = case["root"]
        bpm = case["bpm"]
        genre_name = case.get("genre", "metal_mid")
        mode = case.get("mode", "phrygian_dominant")
        seed = seed_override if seed_override is not None else case.get("seed", 42)

        base_track_id = case.get("track_id") or f"{root}_{bpm}_{mode}_{genre_name}".replace("#", "s")
        # With a seed override, use a separate name so variants do not overwrite each other
        track_id = base_track_id if seed_override is None else f"{base_track_id}_s{seed_override}"

        # Load the genre; keys_voicing can be overridden per test case (A/B test)
        genre = genres.load_genre(genre_name)
        genre["keys_voicing"] = case.get("keys_voicing", genre.get("keys_voicing", "triad"))

        # Ending convention for the A/B listening test: taper (thinning out) vs.
        # double fill (emphasis). Extends the track_id with the variant name.
        if ending == "fill":
            genre["outro_taper_bars"] = 0
            genre["outro_fill_bars"] = 2
            base_track_id = f"{base_track_id}_fill"
        elif ending == "taper":
            genre["outro_fill_bars"] = 1
            base_track_id = f"{base_track_id}_taper"

        # Build the song structure via arrange.build_track (mode from the test case)
        track = arrange.build_track(genre, mode, root, seed,
                                    os.path.join(PROJECT_ROOT, "grooves"), bpm=bpm)

        # Write MIDI files (groove segments + tracks)
        midi_out.write_track_files(
            track_id,
            track["groove_segments"],
            track["bass"],
            track["gtr_l"],
            track["gtr_r"],
            track["keys"],
            bpm,
            seed=seed,
            fill=track["fill"],
            ring_out=track["ring_out"],
        )

        template_name = genre.get("template", "metal")
        wav_path = render.render(track_id, bpm, total_bars=track["total_bars"],
                                 template=template_name)
        master.master_track(wav_path, target_lufs=-14.0)
        print(f"Rendered {track_id} -> {wav_path} (-14 LUFS)")

        catalog.append({
            "track_id": track_id,
            "genre": genre_name,
            "mode": mode,
            "root": root,
            "bpm": bpm,
            "seed": seed,
            "bars": track["total_bars"],
            "seconds": round(track["total_bars"] * 4 * 60 / bpm, 1),
            "sections": [s.name for s in track["sections"]],
            "harmonic_functions": track["harmonic_functions"],
            "file": f"{track_id}.wav",
        })

    # Write the catalog manifest only in a production run (without filters) –
    # a single listening test must not overwrite the manifest of the 27-track matrix.
    if not filters:
        out_dir = os.path.join(PROJECT_ROOT, "out")
        os.makedirs(out_dir, exist_ok=True)
        manifest_path = os.path.join(out_dir, "catalog.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(catalog, f, indent=2, ensure_ascii=False)
        print(f"Catalog manifest: {manifest_path} ({len(catalog)} tracks)")


if __name__ == "__main__":
    main()
