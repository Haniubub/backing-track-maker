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
    """Trennt Genre-Filter von Optionen.

    Rückgabe: (filters, seed_override, ending). Genre-Filter sind Teilstreicher
    (z.B. "blues"), --seed N übersteuert den Testfall-Seed (andere
    Interpretation), --ending taper|fill wählt die Schluss-Konvention
    (Ausduennung vs. doppelter Fill) fuer einen A/B-Hörtest.
    """
    filters = []
    seed_override = None
    ending = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--seed":
            if i + 1 >= len(argv):
                raise SystemExit("--seed braucht einen Wert, z.B. --seed 55")
            seed_override = int(argv[i + 1])
            i += 2
        elif a.startswith("--seed="):
            seed_override = int(a.split("=", 1)[1])
            i += 1
        elif a == "--ending":
            if i + 1 >= len(argv):
                raise SystemExit("--ending braucht taper oder fill")
            ending = argv[i + 1]
            if ending not in ("taper", "fill"):
                raise SystemExit("--ending muss 'taper' oder 'fill' sein")
            i += 2
        else:
            filters.append(a)
            i += 1
    return filters, seed_override, ending


def select_cases(cases, filters):
    """Filtert Testfälle nach Genre-Teilstrings (schneller Einzel-Hörtest).

    Ohne Filter: alle Fälle (Produktionslauf). Mit Filtern: nur Fälle,
    deren Genre einen der Filter enthält (z.B. "blues" matcht
    blues_rock und blues_shuffle).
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
            f"Kein Fall passt zu {filters} – verfügbare Genres: {', '.join(available)}")
    if filters:
        msg = f"Filter {filters}: {len(cases)} Fall/Fälle -> {[c.get('genre') for c in cases]}"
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
        # Bei Seed-Override eigenen Namen, damit sich Varianten nicht überschreiben
        track_id = base_track_id if seed_override is None else f"{base_track_id}_s{seed_override}"

        # Lade Genre; keys_voicing kann pro Testfall überschrieben werden (A/B-Test)
        genre = genres.load_genre(genre_name)
        genre["keys_voicing"] = case.get("keys_voicing", genre.get("keys_voicing", "triad"))

        # Schluss-Konvention fuer den A/B-Hörtest: Taper (Ausduennung) vs.
        # doppelter Fill (Betonung). Naehrt die track_id mit dem Varianten-Namen.
        if ending == "fill":
            genre["outro_taper_bars"] = 0
            genre["outro_fill_bars"] = 2
            base_track_id = f"{base_track_id}_fill"
        elif ending == "taper":
            genre["outro_fill_bars"] = 1
            base_track_id = f"{base_track_id}_taper"

        # Songform über arrange.build_track erzeugen (Mode aus dem Testfall)
        track = arrange.build_track(genre, mode, root, seed,
                                    os.path.join(PROJECT_ROOT, "grooves"), bpm=bpm)

        # MIDI-Dateien schreiben (Groove-Segmente + Spuren)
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

    # Katalog-Manifest nur beim Produktionslauf (ohne Filter) schreiben –
    # ein Einzel-Hörtest soll das Manifest der 27er-Matrix nicht überschreiben.
    if not filters:
        out_dir = os.path.join(PROJECT_ROOT, "out")
        os.makedirs(out_dir, exist_ok=True)
        manifest_path = os.path.join(out_dir, "catalog.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(catalog, f, indent=2, ensure_ascii=False)
        print(f"Catalog manifest: {manifest_path} ({len(catalog)} tracks)")


if __name__ == "__main__":
    main()
