# Genre-Recherche (musiktheoretische Basis)

Jedes Genre-Profil in config/genres/ ist eine YAML-Datei, die die bestehende
Markov-Kette (src/riff.py) steuert. Keine Riffs sind im Code hartkodiert –
die Charakteristik entsteht aus Parametern: Skala (mode), Tonhöhen-Gewichte
(stay/step/leap), charakteristische Stufen (modes.yaml), Akkordfolge
(progression), Rhythmus-Zellen (cells_*) und Artikulation (note_len_ratio,
powerchord_prob).

## Quellen pro Genre

| Genre | Musiktheoretische Basis | Quelle |
|---|---|---|
| black_metal | Tremolo-Picking (16tel), Moll-Skalen, statische/pedale Harmonik | ultimate-guitar.com "Basics Of Black Metal" |
| death_metal | Phrygian Dominant, chromatische Riffs, starkes Palm-Muting, Downpicking | fretjam.com "How to Play Death Metal Guitar" |
| classic_rock | Minor-Pentatonik über Blues/Seventh, I-IV-V | guitarmusictheory.com; guitarwiz.app "Most Common Chord Progressions" |
| pop_rock | I-V-vi-IV ("Pop-Progression") in Dur | wikipedia.org "I-V-vi-IV progression" |
| synthwave | Aeolian/Dorian/Harmonic Minor, i-VII-VI-VII | theoryhelper.com "Best Scales for Synthwave"; tab-logic.com "Synthwave Chord Progressions" |
| djent | Synkopierte Palm-Mute-Riffs, polymeter-artig in 4/4, sehr tief gestimmt | lyricassistant.com "How to Write Djent Songs" |
| stoner_doom | Langsame, fuzzige Riffs, Blues/Dorian, Pedalton | talkbass.com "Doom/drone/stoner advice"; lyricassistant.com "Doom Metal Songwriting Advice" |

## Skalen-/Modus-Zuordnung

- aeolian (Moll): black_metal, synthwave, ballad, blues_rock
- phrygian_dominant: death_metal, djent, metal_mid, punk, doom, thrash
- harmonic_minor: death_metal (alternativ), thrash
- mixolydian: classic_rock, blues_rock
- ionian (Dur): pop_rock (neu hinzugefügt in config/modes.yaml)
- dorian: stoner_doom, groove_metal, synthwave (alternativ)

## Stimmungen (root_range in MIDI)

- E Standard (40): black_metal, classic_rock, pop_rock, synthwave
- D Standard/Drop C (38): death_metal
- Drop C/A (36): djent, stoner_doom, doom

## Hinweis zur Markov-Kette

Kein Genre ist hartkodiert. Die bestehenden Tests test_all_genre_files_load
und test_matrix_all_genres_build laufen automatisch über jede Datei in
config/genres/ und belegen, dass ein neues Genre rein durch YAML entsteht –
die Markov-Kette erzeugt daraus deterministisch (per seed) die Riffs.

## Weitere Genres (Berklee/Uni-Recherche)

| Genre | Basis | Quelle |
|---|---|---|
| blues_shuffle | 12-Takt-Blues (I-IV-V), Swing-Achtel (triplet) | Berklee PULSE "G Aeolian Groove"; guitarmusictheory.com |
| funk | 16tel-Synkopen, Dorian | Berklee "Funk/Rock and R&B Guitar" (courses.com) |
| soul_rnb | laid-back Achtel, I-vi-IV-V | Berklee "Funk/Rock and R&B Guitar" |
| hard_rock | Achtel-Riffs, I-IV-I-V | online.berklee.edu "Metal Guitar" |
| grunge | Drop-D, Powerchords, leise/laut | online.berklee.edu "Metal Guitar"; guitartuner.io |
| alternative | arpeggiert, I-V-vi-IV | Berklee PULSE (Modalität) |
| surf_rock | Tremolo-Achtel, I-IV | berklee.edu "Long Live the King of Surf Rock" (Dick Dale) |
| heavy_metal | Gallop, i-VI-III-VII | online.berklee.edu "Metal Guitar" |
| power_metal | schnelle 16tel, Harmonic Minor | guitarworld.com "Joe Stump Shred Licks" |
| metalcore | Breakdown, chromatische bII | ultimate-guitar.com "Writing Good Metalcore Riffs" |
| country | Travis-Picking, Major-Pentatonik | online.berklee.edu "Country Guitar" |
| reggae | Offbeat-Skank (2 & 4) | mdwiki.org "Skank (guitar)"; blog.rastatoday.com |
| ambient | modale Sustains (Aeolian/Dorian) | meson.press (Berklee Modi-Lehre); Berklee PULSE |

Alle neuen Genres nutzen dieselbe Markov-Kette. Die "skank"-Zelle (Offbeat)
wurde generisch in src/cells.py ergänzt – kein Genre-spezifisches Hardcoding.


## Offene Frage: Dosierung der Kopplung

Die Werte von pitch_accent_coupling (0.3/0.5/0.7/0.9) sind eine ERSTE
Hypothese, keine bewiesene Herleitung. Wichtig: Die Kopplung ist nur dort
relevant, wo das Genre Tonhöhen-Bewegung hat. Bei fast statischen Genres
(Doom, Stoner/Doom, Ambient – überwiegend Grundton/Sustain) ist der Wert
wirkungslos und damit egal; bei bewegungsreichen Genres entscheidet er
dagegen viel. Die Dosierung muss per Gehör validiert werden – der Wert 0.3
für Doom ist nicht "musikalisch hergeleitet", sondern Platzhalter.
