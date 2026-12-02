# Lizenz-Bestandsaufnahme (EULA-Check)

**Status: teilweise gelöst – eigene Grooves implementiert, Rest vor dem Verkauf prüfen.**

Diese Engine nutzt Freeware-Instrumente und Fremd-Patterns. Die Erstellung von
Musik mit Freeware-Instrumenten ist in der Regel erlaubt; der **Weiterverkauf
von Samples/Loops als eigenständiges Audio-Produkt** ist bei vielen Herstellern
ausdrücklich verboten. Da Backing Tracks genau solche eigenständigen
Audio-Produkte sind, muss jeder Bestandteil einzeln geprüft werden.

## Bestandteile und Risiko

| Bestandteil | Quelle | Risiko für den Verkauf |
|---|---|---|
| grooves/own_*.mid (Drum-Pattern) | **Eigen erzeugt** (src/groove_builder.py aus config/grooves.yaml) | **Kein Risiko** – vollständig eigene Patterns |
| Frühere Legacy-Patterns aus MT Power Drum Kit 2 | MANDA AUDIO | Entfernt – in diesem Repo nicht enthalten |
| Drums-Sound in templates/metal.RPP | MT-PowerDrumKit (MANDA AUDIO) AUi | Mittel – Freeware, kommerzielle Nutzung laut Hersteller erlaubt (Version prüfen) |
| Gitarre/Bass-Sound | Ample Guitar M Lite / Ample Bass P Lite (Ample Sound, VST3i) | Niedrig – Musikproduktion erlaubt, Samples nicht redistribuieren |
| Gitarrenamp | Ignite Emissary (STL Tones), Freeware | Niedrig |
| Cabinet-IR 'RK 4x12 V30 SNH MD421W 45 deg' | Ignite NadIR Bundle (STL Tones) | Niedrig – IR in Produktionen ok, IR-Datei selbst nicht verkaufen |

## Empfehlung

1. **EULAs einholen** (Stand: <Datum>):
   - MANDA AUDIO MT Power Drum Kit: https://www.mt-powerdrumkit.com/ (Lizenztext prüfen)
   - Ample Sound: https://www.amplesound.net/ (EULA/AGML-ABPL Lite)
   - STL Tones / Ignite: https://stltones.com/ (Emissary/NadIR Freeware)
2. **Drum-Pattern ersetzen**: ✅ Erledigt – `grooves/own_*.mid` werden per
   `python -m src.groove_builder` aus `config/grooves.yaml` erzeugt.
   Neue Grooves sind eine neue YAML-Section, keine Fremd-Lizenz.
   Die früheren MT-Power-Patterns sind in diesem Repo nicht enthalten.
3. **Doku aktuell halten**: Dieses Dokument pro Asset mit Lizenz-Status erweitern.

## Entscheidender Punkt

Der **Code** der Engine ist kein Lizenzproblem – er ist vollständig eigen.
Lizenzrelevant sind nur die Klangquellen in den REAPER-Templates. Alle
Drum-Patterns in grooves/ sind eigene Patterns.
