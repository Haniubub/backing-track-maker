# Held notes — SUPERSEDED

> This specification has been replaced by `docs/BREAKS_SPEC.md`.
>
> Reason: research into Band-in-a-Box showed that held chords are not cell
> events (per instrument, per beat) but **bar/chord events across
> instruments** — the three breaks `rest`, `shot` and `hold`. Letting only
> the guitar hold does not read as a gesture; a hold has to be coordinated.
>
> See `docs/BREAKS_SPEC.md` for the full specification.

---

## Original finding (archive)

Measured on `doom`, 55 BPM:

```
Longest notes in beats: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 8.0, 8.0]
Median: 0.5
```

One beat is the upper limit — cells are one beat long. Doom, however, needs
chords that ring for 4–8 seconds. The `beats` attribute for cells
(2–4 beats, rhythmic) stays; the long holds come from the breaks.
