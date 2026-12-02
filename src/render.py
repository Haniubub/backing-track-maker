import os
import re
import shutil
import subprocess

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BARS = 16


def rewrite_template(content: str, bpm: float, total_bars: int,
                     build_dir: str) -> str:
    """Replaces TEMPO, LENGTH, RENDER_FILE and all file references in the RPP template.

    The file references of an item (NAME, FILE, ORIGINAL_FILENAME) are
    rewritten consistently to build/current/<track_name>.mid so that REAPER
    finds the MIDI sources and does not mark any items as offline.
    """
    # Replace the tempo (keep the indentation)
    content = re.sub(
        r'^(\s*)TEMPO\s+[\d.]+',
        rf'\1TEMPO {bpm}',
        content,
        count=1,
        flags=re.MULTILINE
    )

    # Put the render target in the build folder so that the template
    # does not have to contain a machine-specific path
    content = re.sub(
        r'^(\s*)RENDER_FILE\s+"[^"]*"',
        lambda m: f'{m.group(1)}RENDER_FILE "{os.path.join(build_dir, "rendered.wav")}"',
        content,
        count=1,
        flags=re.MULTILINE
    )

    # Adapt item lengths to tempo and song structure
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
        # Track name (exactly 4 spaces) sets the context for the following items
        name_match = re.match(r'^ {4}NAME\s+(\S+)', line)
        if name_match:
            current_name = name_match.group(1)
            continue
        if current_name is None:
            continue

        # Item name (6 spaces, MIDI file): align with the track name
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

        # ORIGINAL_FILENAME (without quotes)
        orig_match = re.match(r'^(\s*)ORIGINAL_FILENAME\s+(\S+)', line)
        if orig_match:
            indent = orig_match.group(1)
            new_path = os.path.join(build_dir, f"{current_name}.mid")
            lines[i] = f'{indent}ORIGINAL_FILENAME {new_path}\n'

    return ''.join(lines)


def render(track_id, bpm, total_bars=BARS, template="metal"):
    # The genre's template: exactly templates/<template>.RPP – one spelling,
    # no fallback (the Mac file system ignores case, Git does not; a clear
    # error is better than a silent match via the other spelling).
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
