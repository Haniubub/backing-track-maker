# Architektur

Universelle Backing-Track-Engine: konfigurationsgetriebene Musikgenerierung
ohne KI-Libraries (nur Markov-Ketten + deterministische Regeln).
Eine Pipeline verwandelt YAML-Genre-Profile + MIDI-Grooves in fertig
gemasterte WAV-Dateien (REAPER-Rendering).

## Pipeline

    config/test_cases.yaml -> genres.load_genre -> arrange.build_track
        -> midi_out.write_track_files (MIDI-Spuren + Groove-Segmente)
        -> render.render (REAPER headless -> WAV)
        -> master.master_track (ffmpeg loudnorm, -14 LUFS)

## Module (src/)

| Modul | Verantwortung |
|---|---|
| model.py | NoteEvent (frozen dataclass, Ticks) |
| cells.py | Rhythmuszellen pro Schlag (rest/sustain/downpm/updown/gallop/revgallop/triplet) |
| markov.py | Generische Markov-Kette: Gewichte, restrict(), with_chord_boost() |
| theory.py | Notennamen->MIDI, Skalen (MODES), Instrumentenbereiche (RANGES), clamp_to_range() |
| modes.py | Lädt/validiert config/modes.yaml (Intervalle, Charakterstufen, Kadenz-Grade) |
| harmony.py | Akkordfolge (progression_degree), Akkordtöne aus Skala, Keys-Begleitung |
| genres.py | Lädt/validiert config/genres/*.yaml |
| groove_analysis.py | kick_beats()/snare_beats() aus Drum-MIDI |
| riff.py | Riff-Generator: Vokabular, Motiv, Akkordkopplung, Kadenz, Voicing, Jitter |
| bass.py | Bass aus Gitarrengrundtönen ableiten (exact/beat) |
| groove_builder.py | Eigene Drum-Grooves aus config/grooves.yaml erzeugen |
| arrange.py | Songform: Sections mit Länge, Besetzung, Groove, Progression |
| midi_out.py | MIDI-Serialisierung, Groove-Segmente aneinanderreihen, Drum-Fills (Snare/Tom-Roll) + Crash-Akzente alle 4 Takte |
| render.py | RPP-Template füllen + REAPER headless rendern |
| master.py | Loudness-Mastering auf -14 LUFS (ffmpeg two-pass linear) |
| batch.py | Pipeline-Orchestrierung über config/test_cases.yaml |

## Musikalische Regeln (alle als pytest abgesichert)

1. Keine Tritonus-Sprünge (6 Halbtöne) in der Tonhöhen-Kette
2. Kadenz am Phrasenende: modusspezifischer Anlauf-Ton (modes.yaml cadence_degrees)
3. Melodie folgt pro Takt der Akkordfolge (with_chord_boost)
4. Kick-Synkopen: Zellengewichte cells_on_kick/cells_off_kick
5. Snare-Backbeat: cells_on_snare (Gitarre spielt auf 2 und 4)
6. Phrasenkontur: beat_velocity (Schlag 1/3 betont)
6b. Rhythmus-Tonhöhen-Kopplung: betonte Anschläge (down) ziehen
    Akkordtöne/Grundton, unbetonte (up) ziehen Durchgangstöne. Die Regel ist
    modal (im Code), die Stärke dosiert das Genre: pitch_accent_coupling (0-1)
7. Determinismus: gleicher Seed -> bitgleiche Events
8. Skalentreue: alle Töne liegen in der Modus-Skala, im Instrumentenbereich

## Konfiguration (nur YAML)

- config/modes.yaml: Skalen, charakteristische Stufen, Kadenz-Grade
- config/genres/*.yaml: komplettes Genre-Profil inkl. arrangement (Songform)
- config/grooves.yaml: eigene Drum-Grooves (neu = neue Section)
- config/test_cases.yaml: Produktions-Matrix (root x bpm x genre x mode x seed)

Neues Genre hinzufügen = neue Datei in config/genres/. Kein Code.
Neuen Groove hinzufügen = Section in config/grooves.yaml, dann
`python -m src.groove_builder`.

## REAPER-Templates (Klang-Klassen)

Der Klang eines Templates ist der Plugin-Zustand (VST-Blöcke mit base64) –
das wird in REAPER gebaut, nicht im Code. Geplante Klassen (eine Datei
templates/<name>.RPP pro Klasse):

| Template | Genres | Instrumente |
|---|---|---|
| metal (bestehend) | die 10 Metal-Genres | verzerrte Gitarre (Emissary), MT-Power-Drums |
| crunch | Rock, Blues, Country, Surf | Clean/Crunch-Amp |
| funk | Funk, Soul | Clean-Gitarre + Piano/E-Piano, anderes Drumkit |
| electronic | Synthwave, Ambient | Synth-Pads, elektronische Drums |
| acoustic | Ballad, Country | akustische Gitarre |

Regeln:
- Jedes neue Template entsteht als KOPIE von metal.RPP (Öffnen, "Save as",
  dann Plugins tauschen) – so bleiben Spurnamen, Item-Pfade und
  Render-Einstellungen identisch.
- Immer exakt die Schreibweise .RPP verwenden (kein Fallback im Code).
- Das Genre-Profil wählt das Template über das Feld `template` (Default
  "metal"); render.py wirft einen klaren Fehler, wenn die Datei fehlt.

## Lizenz

Siehe docs/LICENSING.md (alle Drum-Patterns sind eigene Patterns).
