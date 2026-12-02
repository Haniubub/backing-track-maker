# Spezifikation: Zweiter Gitarrenmodus — Begleitung statt Riff

## Der Befund

Die Gitarren-Engine erzeugt ein **Riff**: eine Linie mit gelegentlichen
Powerchords. Country, Funk und Reggae brauchen aber **Begleitung** — Bass
und Akkord rhythmisch voneinander getrennt, drei bis vier Töne gleichzeitig.

Das sind zwei verschiedene Spielweisen, nicht zwei Klangfarben. Kein
Template und kein Parameter behebt das.

**Country ist der erste Fall, aber nicht der einzige.** Reggae braucht den
Offbeat-Schlag, Funk die Sechzehntel-Akzente. Deshalb ein zweiter Modus,
kein Country-Sonderfall.

## Warum es jetzt geht

| Baustein | Zustand |
|---|---|
| `voice_lead(prev, classes, low, high)` | reine Funktion, nicht an Keys gebunden — liefert die Akkordtöne |
| `snare_beats` + `cells_on_snare` | Zählzeit-Unterscheidung existiert bereits |
| `generate_riff(..., genre, ...)` | Genre-Dict wird durchgereicht, Verzweigung möglich |

Nichts davon muss neu gebaut werden.

---

## 1. Das Feld

```yaml
guitar_mode: riff        # Default — heutiges Verhalten, unverändert
```

Zweiter Wert in diesem Schritt: `boom_chick`.

Später kommen `offbeat` (Reggae) und `stabs` (Funk) als weitere Werte dazu.
Deshalb **ein** Feld mit mehreren Werten, nicht `mode` plus `pattern` —
die zweite Ebene wird nicht gebraucht.

## 2. Was `boom_chick` bedeutet

Der klassische Country-Rhythmus: Basston auf den Zählzeiten 1 und 3, voller
Akkordschlag auf 2 und 4. Das ahmt Kontrabass plus Rhythmusgitarre nach.

Auf die Beat-Indizes 0 bis 3 übersetzt:

| Beat | Was gespielt wird |
|---|---|
| 0 | **Boom**: ein einzelner Ton, der Grundton des aktuellen Akkords |
| 1 | **Chick**: voller Akkord, Ab- und Aufschlag (zwei Achtel) |
| 2 | **Boom**: ein einzelner Ton, die **Quinte** des aktuellen Akkords |
| 3 | **Chick**: voller Akkord, Ab- und Aufschlag |

Der Wechsel zwischen Grundton und Quinte ist der Kern — er erzeugt die
Illusion eines mitspielenden Bassisten und gibt einem statischen Akkord
Bewegung.

## 3. Der Strum

Ein echter Anschlag ist nicht gleichzeitig: Das Plektrum rollt über die
Saiten. Ohne diesen Versatz klingt es nach Orgel, nicht nach Gitarre.

```yaml
strum_spread_ticks: 12    # Versatz zwischen tiefstem und höchstem Ton
```

Die Töne eines Akkords starten also nacheinander, gleichmäßig über
`strum_spread_ticks` verteilt. Beim Abschlag von unten nach oben, beim
Aufschlag umgekehrt.

Die Akkordtöne kommen aus `voice_lead` mit den Tonhöhenklassen des
aktuellen Akkords. Der Bereich liegt höher als der Boom-Ton:

```yaml
strum_range: [55, 76]     # wo die Akkorde liegen
```

Der Boom-Ton nimmt weiterhin `root_range`.

## 4. Die Falle: `derive_bass`

`derive_bass` nimmt pro Startzeit die **tiefste** Tonhöhe der Gitarre und
verdoppelt sie eine Oktave tiefer.

Bei `boom_chick` würde das auch für die Chick-Schläge greifen — dann spielt
der Bass auf allen vier Zählzeiten mit, statt nur auf 1 und 3. Das zerstört
genau die Trennung, die den Rhythmus ausmacht.

**Regel:** Bei `guitar_mode: boom_chick` folgt der Bass nur den Boom-Tönen,
also den Events auf geraden Beat-Indizes.

Das ist übrigens korrekt so: In Country verdoppelt der Kontrabass tatsächlich
den Wechselbass der Gitarre.

## 5. Was ausdrücklich nicht dazugehört

**Bassläufe zwischen Akkordwechseln** — die zweite Signaturtechnik: Statt von
einem Akkord zum nächsten zu springen, läuft der Bass in Schritten hinauf
oder hinab. Das ist ein eigener Schritt, nachdem `boom_chick` hörbar trägt.

**Palm Muting** — die Johnny-Cash-Variante, bei der die Saiten abgedämpft
werden, um einen Snare-ähnlichen Klang zu erzeugen. Das braucht Keyswitches
in der Sample-Library, nicht Rhythmuslogik.

**Powerchords.** Bei `boom_chick` ist `powerchord_prob` wirkungslos — die
Akkorde kommen vollständig aus `voice_lead`, mit Terz.

---

## 6. Tests

- **`test_guitar_mode_riff_neutral`** — bei `guitar_mode: riff` (bzw.
  fehlendem Feld) sind die Events bitgleich zum heutigen Stand.
- **`test_boom_chick_beat_structure`** — auf geraden Beats genau ein Event,
  auf ungeraden mindestens drei.
- **`test_boom_alternates_root_fifth`** — Beat 0 trägt den Grundton des
  aktuellen Akkords, Beat 2 dessen Quinte.
- **`test_chick_is_chord_tones`** — jede Tonhöhenklasse eines Chick-Schlags
  gehört zum aktuellen Akkord.
- **`test_strum_is_spread`** — die Events eines Chick-Schlags starten nicht
  alle zur selben Zeit; die Spanne entspricht `strum_spread_ticks`.
- **`test_bass_follows_boom_only`** — bei `boom_chick` existiert kein
  Bass-Event auf einem ungeraden Beat.

Der vorletzte Test ist der, der über den Klang entscheidet. Ohne Versatz
klingt es nach Tasteninstrument.

---

## 7. Reihenfolge

1. Feld, Validierung, Neutral-Test. `guitar_mode: riff` überall — nichts
   ändert sich, alle Tests bleiben grün.
2. `boom_chick` implementieren, **nur in `country`** setzen, rendern, hören.
3. Wenn es trägt: `strum_spread_ticks` und `strum_range` nach Gehör
   justieren.
4. Erst danach überlegen, ob `offbeat` und `stabs` dazukommen.

Nicht mehrere Modi auf einmal bauen. Bei einem schlechten Ergebnis wäre sonst
unklar, ob die Idee oder die Umsetzung schuld ist.
