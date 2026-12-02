import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.render import rewrite_template


def test_rewrite_template_consistent_file_refs():
    template = (
        "  <TRACK\n"
        "    NAME gtr_l\n"
        "    <ITEM\n"
        "      NAME gtr.mid\n"
        "        FILE \"/old/path/gtr.mid\" QN\n"
        "        ORIGINAL_FILENAME /old/path/gtr.mid\n"
        "    >\n"
        "  <TRACK\n"
        "    NAME drums\n"
        "    <ITEM\n"
        "      NAME drums\n"
        "        FILE \"/old/path/drums.mid\" QN\n"
        "        ORIGINAL_FILENAME /old/path/drums.mid\n"
        "    >\n"
    )
    out = rewrite_template(template, 140, 16, "/build/current")
    assert 'NAME gtr_l.mid' in out
    assert 'FILE "/build/current/gtr_l.mid" QN' in out
    assert 'ORIGINAL_FILENAME /build/current/gtr_l.mid' in out
    # Drums-Item: NAME drums bleibt (kein .mid), Referenzen konsistent
    assert 'FILE "/build/current/drums.mid" QN' in out
    assert 'ORIGINAL_FILENAME /build/current/drums.mid' in out
    # Keine alten Pfade mehr
    assert "/old/path" not in out


def test_rewrite_template_tempo_and_length():
    template = "  TEMPO 120.0\n  LENGTH 27.428571\n"
    out = rewrite_template(template, 140, 16, "/build/current")
    assert "TEMPO 140" in out
    assert "LENGTH 27.428571" in out


def test_rewrite_template_render_file():
    template = '  RENDER_FILE "build/current/rendered.wav"\n'
    out = rewrite_template(template, 140, 16, "/build/current")
    assert 'RENDER_FILE "/build/current/rendered.wav"' in out
