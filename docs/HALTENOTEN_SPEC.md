# Gehaltene Noten — SUPERSEDED

> Diese Spezifikation ist durch `docs/BREAKS_SPEC.md` ersetzt.
>
> Grund: Die Recherche zu Band-in-a-Box hat gezeigt, dass gehaltene Akkorde
> keine Zellen-Events (pro Instrument, pro Schlag) sind, sondern **Takt-/
> Akkord-Ereignisse über Instrumente hinweg** — die drei Breaks `rest`,
> `shot` und `hold`. Nur die Gitarre halten zu lassen, liest sich nicht als
> Geste; ein Hold muss koordiniert sein.
>
> Siehe `docs/BREAKS_SPEC.md` für die vollständige Spezifikation.

---

## Ursprünglicher Befund (Archiv)

Gemessen an `doom`, 55 BPM:

```
Längste Noten in Schlägen: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 8.0, 8.0]
Median: 0.5
```

Ein Schlag ist die Obergrenze — Zellen sind einen Schlag lang. Doom braucht
aber Akkorde, die 4–8 Sekunden stehen. Das `beats`-Attribut für Zellen
(2–4 Schläge, rhythmisch) bleibt; die langen Halten kommen aus den Breaks.
