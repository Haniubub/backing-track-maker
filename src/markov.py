from typing import List, Dict, Hashable, Set

class MarkovChain:
    def __init__(self, states: List[Hashable],
                 weights: Dict[tuple, float],
                 temperature: float = 0.0):
        """
        states: Liste der Zustände (beliebige hashbare Werte)
        weights: dict {(from, to): gewicht}, fehlende Paare gelten als 0
        temperature: Konstante, die vor der Normierung auf alle Zellen
                     addiert wird. 0 = strikt, hoch = zunehmend zufällig.
        """
        self.states = list(states)
        self.weights = dict(weights)
        self.temperature = temperature

    def next(self, current, rng):
        """Zieht den Folgezustand. rng ist ein random.Random-Objekt."""
        # Sammle alle möglichen Folgezustände und ihre Gewichte
        candidates = []
        for to in self.states:
            w = self.weights.get((current, to), 0.0) + self.temperature
            if w > 0:
                candidates.append((to, w))
        if not candidates:
            raise ValueError(f"No outgoing transitions from state {current}")

        # Normiere Gewichte
        total = sum(w for _, w in candidates)
        # Ziehe einen Zustand gemäß Gewichten
        r = rng.random() * total
        cumulative = 0.0
        for to, w in candidates:
            cumulative += w
            if r <= cumulative:
                return to
        # Fallback (sollte nie passieren)
        return candidates[-1][0]

    def with_contour(self, direction, bias: float):
        """Moduliert Übergänge in dieselbe Richtung wie der letzte Schritt.

        direction: +1 (aufwärts), -1 (abwärts), 0 (gleich).
        bias = 0.0 ist neutral (identisch zur Kette).
        bias > 0: Kontinuität (Läufe), bias < 0: Umkehr (Bögen).
        """
        if bias == 0.0:
            return self
        new_weights = {}
        for (frm, to), w in self.weights.items():
            nw = w
            if frm != to and direction != 0:
                step_dir = 1 if to > frm else -1
                if step_dir == direction:
                    factor = 1.0 + bias
                    nw = w * factor
            new_weights[(frm, to)] = nw
        return MarkovChain(self.states, new_weights, self.temperature)

    def with_chord_boost(self, chord_tones, factor: float):
        """Gibt eine neue Kette zurück, in der Übergänge zu Akkordtönen
        (außer Selbstschleifen) mit factor multipliziert werden.

        Damit wird die Tonhöhen-Wahl pro Takt auf den aktuellen Akkord
        ausgerichtet, ohne die Grundstruktur (stay/step/leap) zu verlieren.
        """
        chord_tones = set(chord_tones)
        new_weights = {}
        for (frm, to), w in self.weights.items():
            nw = w * factor if (frm != to and to in chord_tones) else w
            new_weights[(frm, to)] = nw
        return MarkovChain(self.states, new_weights, self.temperature)

    def with_chord_extension(self, pitches, in_weight: float,
                             out_weight: float):
        """Erweitert die Kette um Akkordtöne, die nicht im Vokabular liegen.

        Die neuen Zustände sind nur Ziele: Sprünge hin (s -> t) bekommen
        in_weight, Schritte zurück (t -> s) out_weight; Verweilen auf t
        hat Gewicht 0 (Durchgangs-/Zielton statt Liegeton). Liegen keine
        neuen Töne vor, wird dieselbe Kette zurückgegeben (neutral).
        """
        new_pitches = [p for p in pitches if p not in self.states]
        if not new_pitches:
            return self
        new_weights = dict(self.weights)
        for t in new_pitches:
            for s in self.states:
                new_weights[(s, t)] = in_weight
                new_weights[(t, s)] = out_weight
        return MarkovChain(self.states + new_pitches, new_weights,
                           self.temperature)

    def restrict(self, allowed_states: Set[Hashable]):
        """Gibt eine neue Kette zurück, die nur die erlaubten Zustände
        enthält. Die Gewichte werden nicht neu normiert – die Normierung
        erfolgt bei jedem Aufruf von next über die Kandidaten."""
        new_states = [s for s in self.states if s in allowed_states]
        new_weights = {}
        for (frm, to), w in self.weights.items():
            if frm in allowed_states and to in allowed_states:
                new_weights[(frm, to)] = w
        return MarkovChain(new_states, new_weights, self.temperature)
