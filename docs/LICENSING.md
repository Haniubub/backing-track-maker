# License review (EULA check)

**Status: partly resolved. Original grooves are implemented; the remaining sound sources must be checked before selling tracks.**

This engine uses freeware instruments. Making music with freeware instruments is usually allowed. Many vendors, however, explicitly prohibit **reselling samples or loops as a standalone audio product**. Backing tracks are exactly that kind of standalone audio product, so every component has to be checked individually.

## Components and risk

| Component | Source | Risk when selling |
|---|---|---|
| grooves/own_*.mid (drum patterns) | **Generated in-house** (src/groove_builder.py from config/grooves.yaml) | **None** – fully original patterns |
| Former legacy patterns from MT Power Drum Kit 2 | MANDA AUDIO | Removed – not included in this repository |
| Drum sound in templates/metal.RPP | MT-PowerDrumKit (MANDA AUDIO) AUi | Medium – freeware; commercial use allowed according to the vendor (check the version) |
| Guitar and bass sound | Ample Guitar M Lite / Ample Bass P Lite (Ample Sound, VST3i) | Low – music production allowed, do not redistribute samples |
| Guitar amp | Ignite Emissary (STL Tones), freeware | Low |
| Cabinet IR 'RK 4x12 V30 SNH MD421W 45 deg' | Ignite NadIR bundle (STL Tones) | Low – IR fine in productions, do not sell the IR file itself |

## Recommendations

1. **Collect the EULAs** (as of: <date>):
   - MANDA AUDIO MT Power Drum Kit: https://www.mt-powerdrumkit.com/ (check the license text)
   - Ample Sound: https://www.amplesound.net/ (EULA/AGML-ABPL Lite)
   - STL Tones / Ignite: https://stltones.com/ (Emissary/NadIR freeware)
2. **Replace the drum patterns:** ✅ Done – `grooves/own_*.mid` are generated with
   `python -m src.groove_builder` from `config/grooves.yaml`.
   A new groove is a new YAML section, with no third-party license.
   The former MT Power patterns are not included in this repository.
3. **Keep this document current:** add the license status of every new asset.

## Key point

The engine's **code** is not a licensing issue – it is entirely original.
Only the sound sources in the REAPER templates are license-relevant. All
drum patterns in grooves/ are original patterns.
