from typing import List, Dict, Hashable, Set

class MarkovChain:
    def __init__(self, states: List[Hashable],
                 weights: Dict[tuple, float],
                 temperature: float = 0.0):
        """
        states: list of states (any hashable values)
        weights: dict {(from, to): weight}, missing pairs count as 0
        temperature: constant added to all cells before
                     normalization. 0 = strict, high = increasingly random.
        """
        self.states = list(states)
        self.weights = dict(weights)
        self.temperature = temperature

    def next(self, current, rng):
        """Draws the next state. rng is a random.Random object."""
        # Collect all possible next states and their weights
        candidates = []
        for to in self.states:
            w = self.weights.get((current, to), 0.0) + self.temperature
            if w > 0:
                candidates.append((to, w))
        if not candidates:
            raise ValueError(f"No outgoing transitions from state {current}")

        # Normalize weights
        total = sum(w for _, w in candidates)
        # Draw a state according to the weights
        r = rng.random() * total
        cumulative = 0.0
        for to, w in candidates:
            cumulative += w
            if r <= cumulative:
                return to
        # Fallback (should never happen)
        return candidates[-1][0]

    def with_contour(self, direction, bias: float):
        """Modulates transitions in the same direction as the last step.

        direction: +1 (up), -1 (down), 0 (same).
        bias = 0.0 is neutral (identical to the chain).
        bias > 0: continuity (runs), bias < 0: reversal (arches).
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
        """Returns a new chain in which transitions to chord tones
        (except self-loops) are multiplied by factor.

        This aligns the pitch choice per bar with the current chord
        without losing the basic structure (stay/step/leap).
        """
        chord_tones = set(chord_tones)
        new_weights = {}
        for (frm, to), w in self.weights.items():
            nw = w * factor if (frm != to and to in chord_tones) else w
            new_weights[(frm, to)] = nw
        return MarkovChain(self.states, new_weights, self.temperature)

    def with_chord_extension(self, pitches, in_weight: float,
                             out_weight: float):
        """Extends the chain with chord tones that are not in the vocabulary.

        The new states are targets only: leaps there (s -> t) get
        in_weight, steps back (t -> s) out_weight; staying on t
        has weight 0 (passing/target note rather than a held note). If there are no
        new notes, the same chain is returned (neutral).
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
        """Returns a new chain that contains only the allowed states.
        The weights are not renormalized – normalization
        happens on every call to next, over the candidates."""
        new_states = [s for s in self.states if s in allowed_states]
        new_weights = {}
        for (frm, to), w in self.weights.items():
            if frm in allowed_states and to in allowed_states:
                new_weights[(frm, to)] = w
        return MarkovChain(new_states, new_weights, self.temperature)
