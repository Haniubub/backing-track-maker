# Drum-Fills – Spezifikation

Ziel: Das Schlagzeug soll Phrasen- und Formübergänge markieren, statt einen
Takt minutenlang zu wiederholen ("Metronom mit Klangfarbe").

## Ist-Zustand (verifiziert)

- `src/groove_builder.py` hat bereits `fill_events(rng, tpb)`: ein 1-Takt-Fill
  (Backbeat auf 0/2, 16tel-Tom/Snare-Roll auf Schlag 3) – prozedural, nicht aus YAML.
- `src/midi_out.py` `_build_groove_events` ersetzt den **letzten Takt jedes
  Sections** durch den Fill, plus Crash-Akzent alle 4 Takte
  (`crash_accent_event`).
- **Problem:** Sections sind 40–48 Takte lang → ein Fill feuert nur alle ~40+
  Takte (nur an Formübergängen). Es gibt KEINE periodischen Fills innerhalb
  der Phrasen und keinen konfigurierbaren Fill-Groove. Deshalb klingt es wie
  ein Metronom.

## Regel (Code, universell)

1. Ein Fill **ersetzt NUR die letzten zwei Schläge** (Beat 2-3) eines Takts.
   Der Groove läuft auf Beat 0-1 normal weiter – der Fill **baut auf**, er
   nimmt nichts weg. (Früher wurde der ganze Takt geleert: dünner als der
   Groove = Loch, kein Übergang.)
2. Der Roll läuft über **zwei Schläge**: acht Sechzehntel, Velocity ansteigend
   90 → 120 (Toms/Snare).
3. **Kein eigener Fill-Crash.** Der Crash kommt weiterhin alle 4 Takte aus
   `crash_accent_event` – sonst überlagern sich bei `fill_every` und
   4-Takt-Raster zwei Crashes.
4. `fill_every` zählt **innerhalb der Section** (wird pro Section neu
   angesetzt), damit der Fill nicht mitten in eine Phrase fällt, wenn die
   Section-Länge (40/8/4) nicht durch die Periode teilbar ist.

## Dosierung (Genre-YAML)

```yaml
fill_every: 8                 # alle 8 Takte: Beat 2-3 des 8. Takts als Roll
fill_at_section_end: true     # zusätzlich vor jedem Section-Wechsel
```

- `fill_every` (optional, int ≥ 1): Periodenlänge in Takten, innerhalb der
  Section. Ohne Feld = keine periodischen Fills (neutral).
- `fill_at_section_end` (optional, bool): letzter Takt vor jedem Section-
  Wechsel. Default = heutiges Verhalten (true), damit Genres ohne Feld
  bit-identisch bleiben.
- `fill_groove` (optional, VERSCHOBEN): ein Fill-Groove aus `grooves.yaml`
  bräuchte Tom-Unterstützung in `groove_builder` (dort gibt es nur
  kick/snare/crash/hihat/ride). Der prozedurale `fill_events` (Toms-Roll) ist
  der eigentliche Fill. `fill_groove` kommt als eigener Schritt, wenn andere
  Fill-Typen (z.B. synkopierte Fills ohne Toms) gebraucht werden.

## Fill-Groove-Auswahl

- Der Fill-Groove ist ein **eigener 1-Takt-Loop** in `grooves.yaml` (z. B.
  `own_metal_fill`: mehr Toms, 16tel, Crash am Ende). Das ist dieselbe Sache
  wie ein normaler Groove – nur mit anderem Inhalt. `groove_builder` muss ihn
  nicht besonders behandeln.
- Pro Template-Klasse je ein passender Fill (crunch/electronic/acoustic) –
  entspricht der bestehenden Groove-/Template-Aufteilung.

## Neutral-Test (0 = bit-identisch)

- Genres ohne die drei Felder erzeugen **exakt** die heutigen Drums
  (prozeduraler Fill nur am Section-Ende, Crash alle 4 Takte). Verifiziert als
  Golden-Test gegen den Ist-Stand.

## Validierung (genres.py)

- `fill_groove` muss ein existierender Groove-Name aus `grooves.yaml` sein
  (unbekannt → ValueError, wie bei Zellen).
- `fill_every` int ≥ 1; `fill_at_section_end` bool.

## Tests

- Periodischer Fill: bei `fill_every: 8` sind Takt 7, 15, 23 … Fills
  (Tom/Snare-Roll vorhanden, Normal-Groove im Fill-Takt entfernt).
- Section-End-Fill: letzter Takt vor einem Section-Wechsel ist ein Fill.
- `fill_groove`: der Fill-Takt nutzt die Noten des konfigurierten Grooves.
- Neutral: ohne Felder → identische Drums wie vorher.
- Crash liegt auf jedem Fill-Beginn.

## Zweiter Schritt (später, hier nicht umgesetzt)

Der Fill darf die Gitarre nicht ignorieren: im Fill-Takt setzt die Gitarre aus
oder setzt einen Akzent. Das ist ein eigener Schritt NACH den Fills – sonst
klingt ein Trommel-Übergang gegen ein stur weiterlaufendes Riff zerrissen.
Mechanik-Vorschlag für später: der Fill-Takt wird an die Gitarre gemeldet
(Flag pro Takt), die dort `cells_on_kick` auf "rest" setzt oder den letzten
Anschlag akzentuiert. Entscheidung nach dem Hörtest der Fills.
