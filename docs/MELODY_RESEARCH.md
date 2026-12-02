# Melody Research: When Does a Melody Sound Good — and When Childish, Cheap, or Random?

Scientific basis for the next iteration of melody generation.
Sources: music psychology (Huron, Meyer), melodic cognition (Narmour),
musical statistics (Physica A).

---

## 1. Expectation Is the Core (Huron, Meyer)

- **Leonard Meyer (1956), "Emotion and Meaning in Music":** Emotion arises
  when an expectation is built and then DELAYED or (dosed) violated. Pure
  expectation fulfillment = boring; pure violation = chaos.
- **David Huron (2006), "Sweet Anticipation" (MIT Press):** The brain
  constantly predicts the music (predictive coding). The ITPRA model
  (Imagination, Tension, Prediction, Reaction, Appraisal) describes how
  emotional effect comes from the difference between prediction and event
  – positive when the surprise resolves "well".

  **Consequence:** The sweet spot lies between predictable and surprising.
  This is exactly what our Markov chain is: transition weights ARE
  expectations. "Cheap/childish" = expectation always fulfilled;
  "random" = expectation never fulfilled.

## 2. Implication-Realization: Intervals Create Obligations (Narmour)

- **Eugene Narmour (1990), Implication-Realization Model:** Every melodic
  interval creates an "implication" (an expectation about the next tone):

  1. **Gap-Fill:** A large leap implies a return into the gap – steps in
     the OPPOSITE direction.
  2. **Process:** Small steps (seconds) imply continuation in the same
     direction.
  3. **Reversal:** After large leaps, the melody tends to reverse.

  **Consequence:** A melody sounds "random" when it constantly breaks these
  obligations (leaps without gap-fill). It sounds "unimaginative" when it
  NEVER leaps (only seconds = nursery-rhyme pattern).

## 3. Statistics of Good Melodies (Zipf, Entropy)

- Melodies follow **power-law distributions**: small intervals (seconds)
  dominate, large leaps are rare but present (Zipf-like).
- **Entropy sweet spot:** Too little entropy = predictable/boring; too much
  = incomprehensible/random. Good melodies lie in between.
- Sources: "The mathematical analysis of the structure of some songs"
  (Physica A, 2005), "Entropy, energy, and instability in music"
  (Physica A, 2022).

---

## 4. The Crucial Reframing: This Is Backing Music, Not a Melody

Huron and Narmour describe MELODIES – music you LISTEN to. A backing
track is the opposite: the foundation for someone who PLAYS. The guitarist
delivers the surprise; the track delivers the reliability.

**Predictability is not a flaw here – it is the function.** Whoever
practices over a chord progression must know what comes next; otherwise
they cannot prepare. A track that surprises them sabotages its own
purpose.

Therefore "childish" and "boring" are two DIFFERENT things for backing
tracks:

- **Childish** = the accompaniment itself sounds like a melody and takes
  the soloist's space away.
- **Boring** = no development at all over four minutes – and that is
  solved by SONG FORM (arrange.py), not by melodic fine-tuning.

**Consequences for the research above:**

- The entropy sweet spot exists, but for accompaniment it sits notably
  LOWER than for melodies.
- Gap-fill matters for a bass run or a lead fill voice; for a rhythm
  guitar riff repeated 16 times it is nearly meaningless.
- What backing tracks need is variation on a DIFFERENT timescale: not
  note-to-note, but section-to-section. Chorus denser than verse, break
  sparse. That infrastructure already exists in arrange.py (sections
  with their own density, groove, progression, and instrumentation).

**Rule of thumb:** If a track sounds "boring" while listening, look at
the SONG FORM first. Melodic fine-tuning would be the wrong answer there.

---

## 5. What This Means for Our Engine

| Observation | Scientific basis | Engine consequence (priority-ordered) |
|---|---|---|
| Track feels "boring" over minutes | No section-level development | Check/strengthen song form first (section density, groove changes, fills) |
| Accompaniment steals the soloist's space | Accompaniment sounds like a melody (too much entropy) | Lower melodic activity: smaller vocabulary, more stays, fewer leaps |
| Riff sounds random | Leaps without gap-fill, too much entropy | Secondary: gap-fill rule for lead/bass voices only |

**Priorities for the next iteration:**

1. **Song-form contrast** (section-to-section variation) – the real lever
   against "boring" for backing tracks.
2. **Reliability of the accompaniment** – keep entropy LOW; the soloist
   provides the surprise.
3. **Gap-fill only for secondary voices** (bass runs, lead fills) – a
   musical fact in code, dosage per genre, like pitch_accent_coupling.

## Sources

- Huron, D. (2006). Sweet Anticipation. MIT Press. https://direct.mit.edu/books/monograph/1961
- Meyer, L. (1956). Emotion and Meaning in Music. University of Chicago Press.
- Narmour, E. (1990). The Implication-Realization Model. University of Chicago Press.
- Lerdahl & Jackendoff (1983). A Generative Theory of Tonal Music. MIT Press.
- Empirical Musicology Review: Review of Huron. http://www.psy.mq.edu.au/me2/uploads/publications/review_of_david_huron_sweet_anticipation.pdf
- "The mathematical analysis of the structure of some songs", Physica A (2005). https://www.sciencedirect.com/science/article/abs/pii/S0378437105003547
- "Entropy, energy, and instability in music", Physica A (2022). https://www.sciencedirect.com/science/article/abs/pii/S0378437122009232

---

## 6. Deep Dive: Computational Expectation Models (IDyOM)

The Information Dynamics of Music model (IDyOM, Pearce 2005/2018) is the
reference computational model of musical expectation. It combines:

- **Short-term model:** n-gram statistics over the current piece (what just
  happened predicts what comes next).
- **Long-term model:** n-gram statistics over a corpus of pieces (genre/style
  priors).

Expectation is measured in information content (surprisal): high surprisal =
unexpected event. Empirical work links IDyOM surprisal to physiological
responses (music-evoked chills; biorxiv 2024).

**Consequence for us:** Our n-gram plan is exactly the short-term model of
IDyOM. The genre profiles (YAML) act as the long-term priors. If we ever
want to measure "how surprising is this riff", IDyOM-style surprisal is the
metric – and there is even a Python reimplementation (GraphIDyOM, arXiv).

## 7. Melodic Contour Archetypes (Huron 1996)

Huron's empirical work on Western folk melodies ("The melodic arch in
Western folksongs") found recurring contour archetypes, most prominently
the **arch**: an ascent to a climax followed by a descent. Contour is
processed pre-attentively and is one of the most robust melodic features
in memory.

**Consequence:** For our engine, contour should follow an arch at the
phrase level – the current contour-bigram works note-to-note; an arch
would be the phrase-level analogue (climax around 2/3 of the phrase).
For backing tracks, though, keep this subtle: the soloist owns the arch.

## 8. Why the Rules Exist: Transmission-Chain Emergence (EPFL)

"Core principles of melodic organisation emerge from transmission chains
with random melodies" (EPFL, infoscience) is a landmark result: start with
RANDOM melodies, let them be copied from person to person, and what
survives converges toward exactly the properties of real melodies –
small intervals dominating, Zipf-like distributions, regular contour.
Iterated transmission acts as a filter for what the human mind retains
and reproduces.

**Consequence:** The rules we encode (small steps, occasional leaps,
contour) are not aesthetic taste – they are what human memory retains.
A "random" melody fails because it is literally not memorizable.

## 9. Fractal / 1/f Properties of Pitch (Nature Comms 2024)

"Stochastic properties of musical time series" (Nature Communications
2024) and "The fractal dimension of music" (arXiv 2004.02612) show that
pitch fluctuations and tempo fluctuations have **1/f-like (self-similar)**
statistics: long-range correlations, neither white noise nor a flat trend.

**Consequence:** A riff that is pure white noise (independent random notes)
lacks the 1/f structure listeners expect. Our Markov chain with stay/step
biases already produces correlations; a 1/f check could become a TEST
(does the pitch series have long-range correlations?) rather than a rule.

## 10. The Keys Niche: Comping, Voice Leading, Inversion Economy

For the keys (keyboard) track, the science-backed practice is:

- **Voice leading ("Chords in Motion", Aebersold/LaVerne):** move each
  chord tone by the SMALLEST possible step when the chord changes. This
  keeps the accompaniment smooth and unobtrusive.
- **Comping economy ("How To Comp", Schott):** accompaniment plays FEW
  notes, on offbeats, leaving space. Density is a stylistic dial, not a
  constant.
- **Inversion economy:** choose inversions so the keys stay in a narrow
  band (no jumping octaves between chords).

**Consequence for us:** Our keys_notes currently plays a fixed 1-3-5-3
arpeggio per chord. The science says: apply VOICE LEADING between chords
so chord tones move minimally, and make density section-dependent
(sparse verse, fuller chorus). That is the concrete keys improvement –
testable (max voice-leading step <= X) and genre-dosable.

## 11. Updated Engine Roadmap (priority-ordered)

1. **Song-form contrast** – the anti-"boring" lever (already in arrange.py).
2. **Keys voice leading** – smooth chord-tone movement between chords,
   density per section. Concrete, testable, solves the keys niche.
3. **Phrase-level arch contour** – subtle, since the soloist owns the arch.
4. **n-Grammes** – the IDyOM short-term model; combine with surprisal
   measurement if we want to quantify "how surprising" a riff is.
5. **1/f diagnostics** – test that pitch series have long-range
   correlations (catch pure-random regressions).

## Additional Sources

- Pearce, M. (2018). "Information dynamics: patterns of expectation and surprise in the perception of music". Connection Science. https://www.tandfonline.com/doi/pdf/10.1080/09540090902733756
- GraphIDyOM: Python reimplementation of IDyOM. arXiv. https://arxiv-org.ezproxy.obspm.fr/html/2607.25787v1
- "Expectation elicits music-evoked chills" (IDyOM measures). biorxiv 2024. https://www.biorxiv.org/content/10.1101/2024.10.02.616280v1.full
- Huron, D. (1996). "The melodic arch in Western folksongs". http://www.music.mcgill.ca/~ich/classes/mumt621_20/papers/huron96melodic.pdf
- "Core principles of melodic organisation emerge from transmission chains with random melodies". EPFL. https://infoscience.epfl.ch/entities/publication/9d29e5f6-5b4f-4cac-9bb9-e8e25e445d27
- "Stochastic properties of musical time series". Nature Communications (2024). https://www.nature.com/articles/s41467-024-53155-y
- "The fractal dimension of music: Melodic contours and time series of pitch". arXiv. https://arxiv.org/ftp/arxiv/papers/2004/2004.02612.pdf
- "Cognitive and sensory expectations independently shape musical expectancy and pleasure". Cambridge. https://cms.mus.cam.ac.uk/publications/cheung-expectations/
- Aebersold/LaVerne. "Chords in Motion" (voice leading).
- "How To Comp". Schott Music.

