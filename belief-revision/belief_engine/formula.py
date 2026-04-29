"""
Propositional logic formula representation.

Formulas are represented as nested objects (an Abstract Syntax Tree).
Every other module in the project consumes or produces these objects.

Connectives:
    Atom        p, q, r, ...
    Not         ~phi
    And         phi & psi
    Or          phi | psi
    Implies     phi -> psi
    Iff         phi <-> psi

We also include constants Top (True) and Bot (False).
"""


class Formula:
    """Base class. Provides common machinery: equality, hashing, printing."""

    def __eq__(self, other):
        # Two formulas are equal iff they have the same structure (syntactically).
        return isinstance(other, type(self)) and self._key() == other._key()

    def __hash__(self):
        return hash((type(self).__name__, self._key()))

    def _key(self):
        # Subclasses override this to return a tuple of their internal data.
        raise NotImplementedError

    def __repr__(self):
        return str(self)


class Atom(Formula):
    """A propositional variable, e.g. p, q, r."""

    def __init__(self, name):
        self.name = name

    def _key(self):
        return (self.name,)

    def __str__(self):
        return self.name


class Top(Formula):
    """The constant True."""

    def _key(self):
        return ()

    def __str__(self):
        return "T"


class Bot(Formula):
    """The constant False (contradiction)."""

    def _key(self):
        return ()

    def __str__(self):
        return "F"


class Not(Formula):
    """Negation: ~phi"""

    def __init__(self, f):
        self.f = f

    def _key(self):
        return (self.f,)

    def __str__(self):
        return f"~{self.f}"


class And(Formula):
    """Conjunction: phi & psi"""

    def __init__(self, left, right):
        self.left = left
        self.right = right

    def _key(self):
        return (self.left, self.right)

    def __str__(self):
        return f"({self.left} & {self.right})"


class Or(Formula):
    """Disjunction: phi | psi"""

    def __init__(self, left, right):
        self.left = left
        self.right = right

    def _key(self):
        return (self.left, self.right)

    def __str__(self):
        return f"({self.left} | {self.right})"


class Implies(Formula):
    """Implication: phi -> psi"""

    def __init__(self, left, right):
        self.left = left
        self.right = right

    def _key(self):
        return (self.left, self.right)

    def __str__(self):
        return f"({self.left} -> {self.right})"


class Iff(Formula):
    """Biconditional: phi <-> psi"""

    def __init__(self, left, right):
        self.left = left
        self.right = right

    def _key(self):
        return (self.left, self.right)

    def __str__(self):
        return f"({self.left} <-> {self.right})"


# --- Convenience: collect all atoms appearing in a formula ---

def atoms_of(f):
    """Return the set of atom names appearing in formula f."""
    if isinstance(f, Atom):
        return {f.name}
    if isinstance(f, (Top, Bot)):
        return set()
    if isinstance(f, Not):
        return atoms_of(f.f)
    if isinstance(f, (And, Or, Implies, Iff)):
        return atoms_of(f.left) | atoms_of(f.right)
    raise TypeError(f"Unknown formula type: {type(f).__name__}")
