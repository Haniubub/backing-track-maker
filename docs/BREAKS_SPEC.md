# Spezifikation: Notenlänge + Breaks (Rest / Shot / Hold / Push)

> Ersetzt HALTENOTEN_SPEC.md. Zwei PHASEN, getrennt bauen und testen:
> Phase 1 = explizite Notenlänge (Grundlage, allein testen), Phase 2 =
> Operatoren (Rest/Shot/Hold/Push). Kein Vier-auf-einmal.

## Kontext (BiaB = Konzepte, MMA = Mechanik)

Band-in-a-Box löst dasselbe Problem seit 35 Jahren kommerziell: Muster bis 8
Schläge, gewichtet, zufällig; Breaks (Rest/Shot/Hold) als Takt-Ereignisse
über Instrumente hinweg; Push (vorgezogener Akkordwechsel).

MMA (GPL, Python, Textformat) liefert die **Mechanik**: Pattern =
`Schlag Länge Velocity` — die **Länge steht an der Note, nicht am Muster**.
Damit fällt die Ein-Schlag-Grenze weg, ohne dass Zellen eine Sonderrolle
bekommen. Zusätzlich `Shift` (Push) und `DefGroove ...End` (Schluss als
eigener Groove — bestätigt das Metal-Schluss-Ergebnis).

**Korrektur:** Haltenoten sind Takt-/Akkord-Ereignisse über Instrumente
(BiaB), nicht Zellen-Events pro Instrument (das war der Fehler der
Haltenoten-Spec).

---

## Phase 1 — Explizite Notenlänge (Grundlage)

**Problem:** Zellen sind einen Schlag lang. doom/stoner_doom/ambient/ballad
brauchen Akkorde, die 4–8 Sekunden stehen (bei 55 BPM ein ganzer Takt).

**Lösung:** Jeder Anschlag bekommt eine **Länge in Schlägen** (MMA-Modell).
Eine Note kann 2, 4 Schläge klingen. Keine Ein-Schlag-Grenze, keine
Sonderrolle der Zelle — `note_len_ratio` skaliert nur Anschläge ohne
explizite Länge (Default 1 Schlag).

```python
CELLS = {
    "downpm":  [(0.0, "down", 0.5), (0.5, "down", 0.5)],   # Achtel, Länge 0.5
    "sustain": [(0.0, "down", 1.0)],                       # voller Schlag
    "hold2":   [(0.0, "down", 2.0)],                       # NEU: 2 Schläge
    "hold4":   [(0.0, "down", 4.0)],                       # NEU: 4 Schläge (Takt)
}
```

- **Taktgrenze:** Eine Note darf nicht in den nächsten Takt reichen
  (Motiv-Wiederholung; sonst Kollision beim Kopieren). `hold4` = 1 Takt, nur
  auf Schlag 0 wählbar; `hold2` auf 0 oder 2. (Filterzeile in der Zellenwahl.)
- **`_resolve_overlaps`** bleibt; durch die Taktgrenze sind echte
  Überlappungen nur Jitter-klein. Test: `hold4` behält ≥ 95 % Länge.
- **Test: `test_doom_median_duration`** — mediane Notendauer bei doom
  > 2 Schläge. Der Ergebnis-Test (misst die Frage, nicht den Mechanismus).

**Phase-1-Reihenfolge:** `length`-Attribut + variable Schrittweite +
Taktgrenzen-Filter. **Keine Genre-Datei ändern** (alle Tests grün, nichts
klingt anders). Dann `hold2`/`hold4` nur in `doom`, rendern, hören.

## Phase 2 — Operatoren (auf Taktebene, über Instrumente)

Bauen auf der Notenlänge auf; **nach** Phase 1, getrennt testen.

| Operator | Was | Herkunft |
|---|---|---|
| **Rest** | Instrument(e) setzen aus —— Atem im Arrangement | BiaB |
| **Shot** | Akkord einmal, dann Pause (Dauer ~60 Ticks/Schlag, geraten) | BiaB |
| **Hold** | Akkord über N Takte halten, über Instrumente koordiniert (`except: [drums]`) | BiaB |
| **Push** | Akkordwechsel vorziehen (`Shift .5` — gerichteter Timing-Versatz) | MMA/BiaB |

**Mechanik:** In MMA sind Rest `*`, stummer Track `-`, Hold = lange Länge,
Push = `Shift`. Auf Taktebene als `breaks`-Eintrag (probabilistisch), mit
Instrumentenliste, Dauer in Takten. `DefGroove ...End` bestätigt: der
**Schluss ist ein eigener Groove** (keine Code-Sonderbehandlung) — die Quelle
für die 9 Schluss-Genres (`outro_style: fade`).

---

## Tests

**Phase 1** (Ergebnis statt Mechanismus):
- `test_note_length_neutral` — ohne lange Längen bitgleich (23+ Genres unberührt).
- `test_hold4_spans_full_bar` — `hold4`-Note = 4 Schläge.
- `test_hold_never_crosses_bar` — kein Event über die Taktgrenze.
- `test_hold4_only_on_downbeat` — `hold4` nur auf Schlag 0, `hold2` auf 0/2.
- `test_hold_survives_resolve_overlaps` — ≥ 95 % Länge nach `_resolve_overlaps`.
- `test_doom_median_duration` — Doom-Media > 2 Schläge. **Der entscheidende.**

**Phase 2:**
- `test_rest_removes_instruments`, `test_shot_then_silence`,
  `test_hold_coordinated_across_instruments`, `test_push_anticipates_change`.
  Alle Wirkung, nicht Mechanismus.

## Reihenfolge

1. **Phase 1 (Notenlänge)** allein — Feld, Validierung, Taktgrenze, Neutral.
   `doom`, hören.
2. **Phase 2 (Operatoren)** — Rest, Shot, Hold, Push nacheinander.
3. Danach: A/B-Varianten, Schluss-Grooves (`DefGroove ...End`-Prinzip),
   BiaB-/MMA-Merkliste vertiefen.

## Was nicht dazugehört

- **Manuell eingetippte Akkorde** — alles generiert/gewichtet; `breaks`-Werte
  sind Dosierung im YAML.
- **Noten über die Motivgrenze** (Phase 1) — die langen Halten kommen als
  Hold-Break (Phase 2).
- **Instrument-interne Klangfarbe** — Sache der Sample-Library, nicht MIDI.
