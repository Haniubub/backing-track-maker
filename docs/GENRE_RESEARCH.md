# Genre research (music-theory basis)

Every genre profile in config/genres/ is a YAML file that steers the existing
Markov chain (src/riff.py). No riffs are hard-coded – the character comes
from parameters: scale (mode), pitch weights (stay/step/leap),
characteristic degrees (modes.yaml), chord progression (progression),
rhythm cells (cells_*) and articulation (note_len_ratio, powerchord_prob).

## Sources per genre

| Genre | Music-theory basis | Source |
|---|---|---|
| black_metal | Tremolo picking (16ths), minor scales, static/pedal harmony | ultimate-guitar.com "Basics Of Black Metal" |
| death_metal | Phrygian dominant, chromatic riffs, heavy palm muting, downpicking | fretjam.com "How to Play Death Metal Guitar" |
| classic_rock | Minor pentatonic over blues/seventh chords, I-IV-V | guitarmusictheory.com; guitarwiz.app "Most Common Chord Progressions" |
| pop_rock | I-V-vi-IV ("pop progression") in major | wikipedia.org "I-V-vi-IV progression" |
| synthwave | Aeolian/Dorian/harmonic minor, i-VII-VI-VII | theoryhelper.com "Best Scales for Synthwave"; tab-logic.com "Synthwave Chord Progressions" |
| djent | Syncopated palm-mute riffs, polymeter-like in 4/4, very low tuning | lyricassistant.com "How to Write Djent Songs" |
| stoner_doom | Slow, fuzzy riffs, blues/Dorian, pedal tone | talkbass.com "Doom/drone/stoner advice"; lyricassistant.com "Doom Metal Songwriting Advice" |

## Scale/mode assignment

- aeolian (minor): black_metal, synthwave, ballad, blues_rock
- phrygian_dominant: death_metal, djent, metal_mid, punk, doom, thrash
- harmonic_minor: death_metal (alternative), thrash
- mixolydian: classic_rock, blues_rock
- ionian (major): pop_rock (newly added in config/modes.yaml)
- dorian: stoner_doom, groove_metal, synthwave (alternative)

## Tunings (root_range in MIDI)

- E standard (40): black_metal, classic_rock, pop_rock, synthwave
- D standard/drop C (38): death_metal
- Drop C/A (36): djent, stoner_doom, doom

## Note on the Markov chain

No genre is hard-coded. The existing tests test_all_genre_files_load and
test_matrix_all_genres_build run automatically over every file in
config/genres/ and show that a new genre comes from YAML alone –
the Markov chain derives the riffs from it deterministically (per seed).

## More genres (Berklee/university research)

| Genre | Basis | Source |
|---|---|---|
| blues_shuffle | 12-bar blues (I-IV-V), swung eighths (triplet) | Berklee PULSE "G Aeolian Groove"; guitarmusictheory.com |
| funk | 16th syncopation, Dorian | Berklee "Funk/Rock and R&B Guitar" (courses.com) |
| soul_rnb | laid-back eighths, I-vi-IV-V | Berklee "Funk/Rock and R&B Guitar" |
| hard_rock | eighth-note riffs, I-IV-I-V | online.berklee.edu "Metal Guitar" |
| grunge | Drop D, power chords, quiet/loud | online.berklee.edu "Metal Guitar"; guitartuner.io |
| alternative | arpeggiated, I-V-vi-IV | Berklee PULSE (modality) |
| surf_rock | tremolo eighths, I-IV | berklee.edu "Long Live the King of Surf Rock" (Dick Dale) |
| heavy_metal | gallop, i-VI-III-VII | online.berklee.edu "Metal Guitar" |
| power_metal | fast 16ths, harmonic minor | guitarworld.com "Joe Stump Shred Licks" |
| metalcore | breakdown, chromatic bII | ultimate-guitar.com "Writing Good Metalcore Riffs" |
| country | Travis picking, major pentatonic | online.berklee.edu "Country Guitar" |
| reggae | offbeat skank (2 & 4) | mdwiki.org "Skank (guitar)"; blog.rastatoday.com |
| ambient | modal sustains (Aeolian/Dorian) | meson.press (Berklee modes curriculum); Berklee PULSE |

All new genres use the same Markov chain. The "skank" cell (offbeat) was
added generically in src/cells.py – no genre-specific hard-coding.


## Open question: coupling strength

The values of pitch_accent_coupling (0.3/0.5/0.7/0.9) are a FIRST
hypothesis, not a proven derivation. Importantly, the coupling only matters
where the genre has pitch movement. In near-static genres (doom,
stoner/doom, ambient – mostly root note/sustain) the value has no effect and
therefore does not matter; in genres with a lot of movement it matters a
great deal. The strength has to be validated by ear – the value 0.3 for doom
is not "derived musically" but a placeholder.
