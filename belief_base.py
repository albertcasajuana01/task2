"""
The belief base and the AGM operations on it.

A belief base is a finite set of propositional formulas, each tagged with a
numerical priority (epistemic entrenchment). Higher priority means the formula
is more important to keep when conflicts force us to give something up.

We implement the three AGM operations:

    Expansion    B + phi    : just add phi.
    Contraction  B - phi    : remove enough formulas so that B no longer
                              entails phi. We use *prioritized kernel
                              contraction*: find every minimal subset of B
                              that entails phi (a "kernel"), and from each
                              kernel drop the formula with the lowest priority.
    Revision     B * phi    : add phi consistently. Defined via the
                              Levi identity:   B * phi = (B - ~phi) + phi.

Reference: Lecture 9 of 02180 (AGM 1985).
"""

from itertools import combinations

from .formula import Formula, Not
from .resolution import entails, is_consistent


class BeliefBase:
    """
    A belief base storing formulas with priorities.

    Internally we store a list of (formula, priority) pairs.
    Priority is a number; default 1. Higher = more important = harder to drop.
    """

    def __init__(self):
        # List of (Formula, priority) tuples.
        self._beliefs = []

    # ----- basic access -----

    def formulas(self):
        """Return the list of formulas (without priorities)."""
        return [f for (f, _) in self._beliefs]

    def items(self):
        """Return the list of (formula, priority) pairs."""
        return list(self._beliefs)

    def __contains__(self, phi):
        """Membership: True iff some belief is syntactically equal to phi."""
        return any(f == phi for (f, _) in self._beliefs)

    def __len__(self):
        return len(self._beliefs)

    def __iter__(self):
        return iter(self.formulas())

    def __str__(self):
        if not self._beliefs:
            return "{}"
        parts = [f"{f} [prio={p}]" for (f, p) in
                 sorted(self._beliefs, key=lambda x: -x[1])]
        return "{ " + ", ".join(parts) + " }"

    # ----- entailment delegated to resolution -----

    def entails(self, phi):
        """Does this belief base entail phi?"""
        return entails(self.formulas(), phi)

    def is_consistent(self):
        """Is this belief base consistent?"""
        return is_consistent(self.formulas())

    # ===== AGM operation 1: EXPANSION =====

    def expand(self, phi, priority=1):
        """
        Expansion: B + phi. Simply add phi to the belief base.

        If phi is already syntactically present, just update its priority
        (keeping the higher of the two, so we never demote a belief).
        """
        if not isinstance(phi, Formula):
            raise TypeError("expand expects a Formula")
        for i, (f, p) in enumerate(self._beliefs):
            if f == phi:
                self._beliefs[i] = (f, max(p, priority))
                return
        self._beliefs.append((phi, priority))

    # ===== AGM operation 2: CONTRACTION =====

    def contract(self, phi):
        """
        Contraction: B - phi. Remove enough formulas so the base no longer
        entails phi. Uses prioritized kernel contraction.

        Special cases:
            - If phi is a tautology, no contraction is possible (we cannot
              make the base stop entailing a tautology). We leave B unchanged.
            - If the base does not entail phi already, do nothing (Vacuity).
        """
        # If we don't entail phi to begin with, there's nothing to do.
        if not self.entails(phi):
            return

        # Find all minimal subsets of B (kernels) that entail phi.
        kernels = self._kernels(phi)

        # If kernels is empty here it means phi is a tautology entailed by
        # the empty set; we cannot contract it. Leave the base unchanged.
        if not kernels:
            return

        # From each kernel, mark the formula with the lowest priority for removal.
        # If two formulas tie, we drop both (safer, still minimal change inside
        # that kernel). This is one common "incision function" choice.
        to_remove = set()
        for kernel in kernels:
            # kernel is a frozenset of indices into self._beliefs
            min_priority = min(self._beliefs[i][1] for i in kernel)
            for i in kernel:
                if self._beliefs[i][1] == min_priority:
                    to_remove.add(i)

        # Rebuild the belief base without the marked formulas.
        self._beliefs = [item for i, item in enumerate(self._beliefs)
                         if i not in to_remove]

    def _kernels(self, phi):
        """
        Find all minimal subsets K of the current belief base such that
        K |= phi.

        Returns a list of frozensets of indices (into self._beliefs).
        We try subsets in increasing size, and skip any superset of a
        kernel we have already found (minimality).
        """
        n = len(self._beliefs)
        indices = list(range(n))
        kernels = []
        for size in range(1, n + 1):
            for subset in combinations(indices, size):
                subset_set = frozenset(subset)
                # Skip if this is a superset of an existing kernel.
                if any(k.issubset(subset_set) for k in kernels):
                    continue
                sub_formulas = [self._beliefs[i][0] for i in subset]
                if entails(sub_formulas, phi):
                    kernels.append(subset_set)
        return kernels

    # ===== AGM operation 3: REVISION (via the Levi identity) =====

    def revise(self, phi, priority=1):
        """
        Revision: B * phi = (B - ~phi) + phi.

        Add phi to the base while preserving consistency: first contract
        by ~phi (so that adding phi cannot produce a contradiction with
        what's already there), then expand by phi.
        """
        if not isinstance(phi, Formula):
            raise TypeError("revise expects a Formula")
        self.contract(Not(phi))
        self.expand(phi, priority=priority)

    # ----- convenience: copy, for use in postulate testing -----

    def copy(self):
        """Return a shallow copy of this belief base."""
        new = BeliefBase()
        new._beliefs = list(self._beliefs)
        return new
