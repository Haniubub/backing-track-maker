import os
import re
import shutil
import subprocess

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BARS = 16


def rewrite_template(content: str, bpm: float, total_bars: int,
                     build_dir: str) -> str:
    """Ersetzt TEMPO, LENGTH, RENDER_FILE und alle Datei-Referenzen im RPP-Template.

    Die Datei-Referenzen eines Items (NAME, FILE, ORIGINAL_FILENAME) werden
    konsistent auf build/current/<track_name>.mid umgeschrieben, damit REAPER
    die MIDI-Quellen findet und keine Items als offline markiert.
    """
    # Tempo ersetzen (Einrückung erhalten)
    content = re.sub(
        r'^(\s*)TEMPO\s+[\d.]+',
        rf'\1TEMPO {bpm}',
        content,
        count=1,
        flags=re.MULTILINE
    )

    # Render-Ziel in den Build-Ordner legen, damit das Template keinen
    # rechnerspezifischen Pfad enthalten muss
    content = re.sub(
        r'^(\s*)RENDER_FILE\s+"[^"]*"',
        lambda m: f'{m.group(1)}RENDER_FILE "{os.path.join(build_dir, "rendered.wav")}"',
        content,
        count=1,
        flags=re.MULTILINE
    )

    # Item-Längen an Tempo und Songform anpassen
    length = total_bars * 4 * 60 / bpm
    content = re.sub(
        r'^(\s*)LENGTH\s+[\d.]+',
        rf'\g<1>LENGTH {length:.6f}',
        content,
        flags=re.MULTILINE
    )

    lines = content.splitlines(keepends=True)
    current_name = None
    for i, line in enumerate(lines):
        # Track-Name (genau 4 Spaces) setzt den Kontext für die folgenden Items
        name_match = re.match(r'^ {4}NAME\s+(\S+)', line)
        if name_match:
            current_name = name_match.group(1)
            continue
        if current_name is None:
            continue

        # Item-Name (6 Spaces, MIDI-Datei): an den Track-Namen angleichen
        item_name = re.match(r'^ {6}NAME\s+(\S+\.mid)', line)
        if item_name:
            lines[i] = f'      NAME {current_name}.mid\n'
            continue

        # FILE "..."
        file_match = re.match(r'^(\s*)FILE "([^"]+)"', line)
        if file_match:
            indent = file_match.group(1)
            new_path = os.path.join(build_dir, f"{current_name}.mid")
            rest = line[file_match.end():]
            lines[i] = f'{indent}FILE "{new_path}"{rest}'
            continue

        # ORIGINAL_FILENAME (ohne Quotes)
        orig_match = re.match(r'^(\s*)ORIGINAL_FILENAME\s+(\S+)', line)
        if orig_match:
            indent = orig_match.group(1)
            new_path = os.path.join(build_dir, f"{current_name}.mid")
            lines[i] = f'{indent}ORIGINAL_FILENAME {new_path}\n'

    return ''.join(lines)


def render(track_id, bpm, total_bars=BARS, template="metal"):
    # Template des Genres: exakt templates/<template>.RPP – eine Schreibweise,
    # kein Fallback (Mac-Dateisystem ignoriert Case, Git nicht; ein klarer
    # Fehler ist besser als ein stiller Treffer über die zweite Schreibweise).
    template_path = os.path.join(PROJECT_ROOT, "templates", f"{template}.RPP")
    if not os.path.isfile(template_path):
        raise FileNotFoundError(
            f"Template not found: templates/{template}.RPP "
            f"(genre template field: '{template}')")

    build_dir = os.path.join(PROJECT_ROOT, "build", "current")
    os.makedirs(build_dir, exist_ok=True)

    with open(template_path, "r", encoding="utf-8") as f:
        content = f.read()

    content = rewrite_template(content, bpm, total_bars, build_dir)

    render_rpp = os.path.join(build_dir, "render.rpp")
    with open(render_rpp, "w", encoding="utf-8") as f:
        f.write(content)

    reaper_cmd = os.environ.get("REAPER_PATH", "reaper")

    try:
        completed = subprocess.run(
            [reaper_cmd, "-renderproject", render_rpp],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True
        )
        if completed.returncode != 0:
            raise subprocess.CalledProcessError(
                completed.returncode,
                completed.args,
                output=completed.stdout,
                stderr=completed.stderr
            )
    except (subprocess.CalledProcessError, OSError) as e:
        raise RuntimeError(f"REAPER render failed: {e}") from e

    rendered_wav = os.path.join(build_dir, "rendered.wav")
    if not os.path.isfile(rendered_wav):
        raise FileNotFoundError(f"Rendered WAV not found: {rendered_wav}")

    out_dir = os.path.join(PROJECT_ROOT, "out")
    os.makedirs(out_dir, exist_ok=True)
    destination = os.path.join(out_dir, f"{track_id}.wav")

    shutil.move(rendered_wav, destination)

    if os.path.exists(render_rpp):
        os.remove(render_rpp)

    return destination
