# Roadmap

Konsolidierter Plan. Prinzip: **erst hören, dann bauen** – jede Priorität kann
durch einen Hörtest kippen. Musikalische Tatsache gehört in den Code, die
Dosierung ins Genre-YAML, jeder Parameter mit Neutral-Test (0 = bitgleich).

## Prioritäten (geordnet)

1. **REAPER-Templates (Klang zuerst)**
   - funk.RPP steht (Clean-Kanal, Piano folgt) – Rest sind 3 Klassen:
     crunch (Rock/Blues/Country/Surf), electronic (Synthwave/Ambient),
     acoustic (Ballad/Country).
   - Regel: jedes Template als Kopie von metal.RPP ("Save as"), exakt .RPP.

2. **Arrangement / Solo-Section (die "Journey")**
   - A-B-A-C: Verse -> Chorus -> Verse -> Bridge mit eigener Progression.
   - Explizite Solo-Section, die für den Solisten Platz lässt (sparsam).
   - Trivial umsetzbar: eine Zeile im arrangement-YAML, kein Code.

3. **Bass-Intelligenz**
   - Bass-Rhythmik an die Kick koppeln (groove_analysis.kick_beats()
     existiert bereits – DRY).
   - Walking-Durchgangston auf "4 und" (Quinte oder chromatische
     Annäherung) – rein deterministisch, testbar.
   - Erst NACH den Templates (sonst beurteilt man Verzerrung statt Groove).

4. **Metadata + CLI (SEO-Brücke)**
   - Aus dem Manifest automatisch YouTube-Titel, Beschreibung mit
     Section-Timestamps und Tags generieren (fast kostenlos, hoher Wert).
   - CLI: "rendere Genre X, Tonart Y" statt manuellem YAML-Editieren.
   - Seed-Sweep für Massenproduktion (Ziel: 100er unterschiedliche Tracks
     pro Genre automatisch) – gleicher Seed = reproduzierbar, anderer
     Seed = andere Interpretation desselben Songs.
   - Dazu erst dann: Seed-Registry (vergebene (genre, mode, root, bpm, seed)-
     Kombinationen) – Eindeutigkeit per ID statt Audio-Vergleich.

5. **Content-ID-Check (Prozess, kein Code)**
   - Einmaliger Test-Upload (DistroKid/YouTube) vor dem Skalieren.
   - Erinnerung: Content ID matcht Audio-Fingerprints, nicht Kompositionen;
     das echte Risiko ist Re-Upload unserer Tracks, nicht Ähnlichkeit.

## Offene Entscheidung (kein Konstruktionsfehler, sondern Design)

1. **Diatonische Halbton-Reibungen Keys↔Gitarre (~20 Genres).** Die strengste
   Lesart der Konflikt-Regel ("jede Keys-pc muss im Track von der Gitarre
   tatsächlich gespielt werden") schlägt bei ~20 Genres an – aber wegen
   DIATONISCHER Halbtöne (Skalentöne, die im selben Takt 1 Halbton auseinander
   liegen, z.B. C# gegen D), nicht wegen chromatischer Fremdtöne. Das ist
   idiomatisch (Vorhalt/Nebenton), keine Konstruktionsfehler wie das
   chromatische G#/G im Blues.
   - Der chromatische Fall ist behoben (chord_qualities + snap, Blues strikt
     getestet, 0 Reibungen).
   - Nur wer die diatonischen Reibungen komplett weg will, muss die Gitarre in
     ALLEN Genres auf Akkordtöne sperren (Chord-Lock, wie im Blues) – das
     entfernt die Melodie-/Riff-Charakteristik. Hörtest entscheidet, nicht ein
     Test.

Erledigt aus demselben Audit:

- **Keys-Offset-Bug**: Keys sind jetzt zeitbehaftete Events pro Section
  (`arrange.py`), geschrieben über `write_events` statt `_write_single_track`
  (`midi_out.py`). In den 16 Genres mit keylosem Intro spielen die Keys
  nicht mehr 4–8 Takte zu früh. Regressionstest:
  `test_blues_shuffle_keys_start_after_intro`.

> **WICHTIG – Blast Radius:** Alle bisherigen Hörurteile, die auf den 16 Genres
> mit keylosem Intro basieren (z.B. `contour_bias` bei stoner_doom, die
> `pitch_accent_coupling`-Dosierungen), wurden auf **verschobenen Keys**
> beurteilt und sind damit unsicher. `out_baseline/` (Referenz) muss nach dem
> Offset-Fix neu gerendert werden. Erst danach dürfen diese Werte weiterverwendet
> oder neu justiert werden (erst hören, dann bauen).
- **Blues-Reibung (auch A7)**: `_snap_quality_bars` sperrt die Gitarre in
  allen `chord_qualities`-Takten auf Akkordtöne (Entscheidung: strikt statt
  idiomatisch belassen). Per-Takt-Konflikt-Test grün:
  `test_blues_shuffle_no_semitone_rubs_per_bar`. Hörtest steht noch aus.
- **Keys-Stimmführung (Code-Regel)**: Block-Voice-Leading (`voice_lead`)
  pro Takt + Durchverbindung über Section-Grenzen (`start_prev`). Kein
  Tastatur-Ratschen mehr (Blues max 22 -> 11 HT), Bewegung zwischen aufeinander-
  folgenden Akkorden: Classic 3.9 / Metal 4.0 / Reggae 4.0 / Funk 3.5–4.4 HT
  (max <= 11). Regressionstests: `test_keys_no_register_drift`,
  `test_snap_quality_bars_arithmetic`, `test_keys_patterns_never_produce_float_ticks`.

## Zurückgestellt (bewusst)

- n-Gramme (IDyOM-Kurzzeitmodell) – erst, wenn die Form und der Klang tragen.
- Gitarren-Slides (Pitch-Bend) – nach den Templates.
- Keys-Rhythmus (comp/stabs) und Voicings (power/shell/open) – nach dem
  Voice-Leading-Hörtest.
- **Keys-Begleitung ohne Rhythmusvielfalt (Nebenfund, Rub-Test).** Das
  Standard-Arpeggio setzt jede Note auf `ticks_per_beat - 20` (= 460 Ticks):
  kein Halt, kein kurzer Stab, alles gleich lang — dasselbe Bild wie bei der
  Gitarre vor den Haltenoten. Quelle: `src/harmony.py:132`, sichtbar gemacht
  durch `tests/test_keys_conflict.py` (die 9×460 waren diese Konstante, keine
  Reibung). Löst die **Breaks-Phase 2** (Shot/Hold, `docs/BREAKS_SPEC.md`).
- Video-Generierung – separater Post-Production-Microservice auf Basis der
  fertigen WAVs + Metadata, niemals in der Core-Engine.

## Nicht-Ziele

- Kein Swing/Jazz, keine ungeraden Taktarten, keine Neo-Soul-Akkorde.
- Keine "Überraschung" in der Begleitung: Vorhersehbarkeit ist die Funktion
  eines Backing Tracks (MELODY_RESEARCH.md, Kapitel 4).

## Rollback-Punkte

- v0.4.0 (vor Drum-Fills), v0.5.0 (vor Voice Leading)
- out_baseline/ = Referenzstand der 27 gemasterten Tracks
