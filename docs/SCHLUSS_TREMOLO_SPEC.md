# Schluss (Ausklang) + Tremolo – Spezifikation

Zwei getrennte Teile: **Teil A** (Schluss/Ausklang – Produktfehler, zuerst) und
**Teil B** (Tremolo). Beide zuerst nur in `metal_mid`.

## Teil A – Schluss (Ausklang)

### Problem (verifiziert im Code)
- `metal_mid`-Outro: 8 Takte `[drums, bass]`, dann Ende. Es gibt keine
  Ausklang-Takte; die letzte Note/der letzte Crash bricht hart ab.
- `templates/*.RPP`: `RENDER_TRIM 0.000001 0.000001 0 0` → **Render-Tail = 0**,
  es gibt keine `RENDER_TAILMS`-Zeile. REAPER schneidet exakt bei `LENGTH` ab
  – der Amp-/Hallausklang der letzten Note fällt weg. Das ist die versteckte
  Falle, NICHT die MIDI-Notenlänge.

### Vier Entscheidungen

1. **Ausklang-Takte gehören IN den Outro-Abschnitt, nicht dahinter.**
   Dann rechnen `LENGTH`, Manifest und Songdauer automatisch mit, und
   `render.py` bleibt (für die Länge) unangetastet. Ein Anhängen NACH dem
   Arrangement wäre der Weg, bei dem später etwas nicht zusammenpasst.
2. **REAPER-Render-Tail: NICHT über `RENDER_TAILMS`.** Die Zeile heißt so nicht –
   REAPER kennt `RENDER_TAILFLAG`/`RENDER_TAILMS` nicht (Project-Load-Warning,
   Einträge werden ignoriert). Der zuverlässige Weg wäre, den „Tail"-Wert im
   Render-Dialog zu setzen und die tatsächlich erzeugte RPP-Zeile nachzusehen –
   aber das wird NICHT gebraucht: Mit `ring_out_bars` und der Gitarre im Outro
   ist der Schluss ohnehin innerhalb der Taktgrenzen fertig (der harte
   Projekt-Schnitt trifft nur den Reverb-Hall, nicht die Note).
3. **Tremolo pro Takt, nicht pro Schlag.** Ein einzelner Tremolo-Schlag zwischen
   normalen Anschlägen ist ein Stottern, kein Tremolo – derselbe Fehler wie die
   gestreuten Powerchords (erste Nacht).
4. **`hold_pitch` gehört zur Zelle, nicht zum Genre.** Falls in `riff.py` jeder
   Anschlag einen eigenen Markov-Schritt bekommt, wird aus dem Tremolo ein Lauf.
   Das ist die Prüfung in B1 – sie entscheidet, ob der Rest funktioniert.

### Teil A – Umsetzung (Stand, metal_mid)
- Outro spielt mit Gitarre (8 Takte), die letzten `ring_out_bars` (3) Takte sind
  der Ausklang: Gitarre Powerchord, Bass Grundton, Keys Tonika-Akkord (je ein
  gehaltener Ton), Drums nur ein Crash auf der Eins. `_ring_out` leert den
  Schlag davor (kein Doppelanschlag). Innerhalb der Taktgrenzen – kein Render-Tail.
- Letzter Takt vor dem Ausklang bekommt einen **Fill** (Tom-Roll), kein
  Doppel-Crash (Grooves mit `crash: [0]` unterdruecken den Akzent-Crash).
- **Dichter Anlauf zum Ende**: `outro_taper_bars` (8) mit **LOG-Kurve**
  (Keep-Anteil 0.75 → 0.15, Velocity 0 dB → −4.4 dB linear in dB), monoton
  nicht-steigend. Alternative `outro_fill_bars` (doppelter Fill als Betonung)
  bleibt als Option; bei ihr wird der Taper nicht angewendet.

### Entscheidung (nach Hörtest)
- **Taper ist der Standard für die Rock-/Metal-Gruppe.** Der Hörtest widerlegt
  die Konvention „Rock endet nachdrücklich": Die Quellen sprechen über *Songs*;
  ein **Backing Track** ist anders – wer darüber spielt, will **Platz zum
  Auslaufen**, nicht dass die Band am Ende aufdreht. Das ist eine
  Produkt-Eigenheit, kein Fehler.
- `outro_fill_bars` (Betonung) bleibt im Code für Genres, wo es passt, oder
  als Option.
- **Offen (nächster Durchgang):** trägt der Taper auch bei Funk, Reggae und
  Ambient, oder ist dort ein (reines) Fade besser?

## Teil B – Tremolo

- Tremolo = schnelle Tonwiederholung über einen ganzen Takt (nicht einzelne
  Schläge). Wird über eine Zelle mit `hold_pitch` (gleiche Tonhöhe über alle
  Tremolo-Anschläge) umgesetzt, damit kein Markov-Lauf entsteht.

### B1-Ergebnis (Recherche, Stand geprüft)

**JA** – jeder Anschlag bekommt einen eigenen Markov-Schritt. In
`src/riff.py` `_generate_motif()` läuft die innere Schleife
`for start, duration, stroke in cell_evs` und zieht pro Stroke einmal
`chain_use.next(current_pitch, rng)`; `current_pitch` wird nach jedem
Stroke aktualisiert. Zellen-Strokes: updown 4, triplet 3, gallop/revgallop 3,
downpm 2, sustain/skank 1, rest 0. Ausnahmen: `root_on_downbeat` (Grundton,
kein next) und Kadenz (eigene Kette).

Konsequenz: `hold_pitch` ist nötig und nicht trivial – es muss die Tonhöhe
einmal pro Tremolo-Zelle ziehen und über deren Strokes einfrieren, den
Markov-Zustand konsistent weiterführen (einfrieren vs. unsichtbar weiterlaufen),
sich zu `root_on_downbeat`/Kadenz definiert verhalten und vor
`_apply_voicing`/`_apply_jitter` ansetzen.
