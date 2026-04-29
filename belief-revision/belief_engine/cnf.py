"""
Conversion of arbitrary propositional formulas to Conjunctive Normal Form (CNF).

A CNF formula is a conjunction of clauses; each clause is a disjunction of literals;
a literal is an atom or its negation.

Internal representation of CNF:
    A CNF is a `frozenset` of clauses.
    A clause is a `frozenset` of literals.
    A literal is a tuple (atom_name: str, is_negated: bool).
        e.g.  ('p', False)  represents  p
              ('p', True)   represents  ~p

Why frozensets?
    Sets give us automatic deduplication of literals within a clause
    (so p | p collapses to p) and of clauses within a CNF.
    Using frozensets makes them hashable, so we can put clauses in a set.

The conversion follows the standard 4-step procedure from the lecture:
    1. Eliminate <->        :   phi <-> psi   ===>   (phi -> psi) & (psi -> phi)
    2. Eliminate ->         :   phi -> psi    ===>   ~phi | psi
    3. Push negations in    :   De Morgan + double negation
    4. Distribute | over &  :   phi | (psi & chi)  ===>  (phi | psi) & (phi | chi)
Plus simplification of T and F constants.
"""

from .formula import (
    Formula, Atom, Top, Bot, Not, And, Or, Implies, Iff,
)


# --- Step 1: Eliminate biconditionals ---

def eliminate_iff(f):
    """Replace every (phi <-> psi) with (phi -> psi) & (psi -> phi)."""
    if isinstance(f, (Atom, Top, Bot)):
        return f
    if isinstance(f, Not):
        return Not(eliminate_iff(f.f))
    if isinstance(f, Iff):
        l = eliminate_iff(f.left)
        r = eliminate_iff(f.right)
        return And(Implies(l, r), Implies(r, l))
    if isinstance(f, (And, Or, Implies)):
        return type(f)(eliminate_iff(f.left), eliminate_iff(f.right))
    raise TypeError(f"Unknown formula type: {type(f).__name__}")


# --- Step 2: Eliminate implications ---

def eliminate_implies(f):
    """Replace every (phi -> psi) with (~phi | psi)."""
    if isinstance(f, (Atom, Top, Bot)):
        return f
    if isinstance(f, Not):
        return Not(eliminate_implies(f.f))
    if isinstance(f, Implies):
        return Or(Not(eliminate_implies(f.left)), eliminate_implies(f.right))
    if isinstance(f, (And, Or)):
        return type(f)(eliminate_implies(f.left), eliminate_implies(f.right))
    raise TypeError(f"Unknown formula type: {type(f).__name__}")


# --- Step 3: Push negations inward (Negation Normal Form) ---

def push_negations(f):
    """
    Move all negations so they appear only directly in front of atoms.
    Uses De Morgan's laws and double-negation elimination.
    Also handles ~T = F and ~F = T.
    """
    if isinstance(f, (Atom, Top, Bot)):
        return f
    if isinstance(f, And):
        return And(push_negations(f.left), push_negations(f.right))
    if isinstance(f, Or):
        return Or(push_negations(f.left), push_negations(f.right))
    if isinstance(f, Not):
        inner = f.f
        if isinstance(inner, Atom):
            return f                                  # ~p stays as ~p
        if isinstance(inner, Top):
            return Bot()                              # ~T = F
        if isinstance(inner, Bot):
            return Top()                              # ~F = T
        if isinstance(inner, Not):
            return push_negations(inner.f)            # ~~phi = phi
        if isinstance(inner, And):
            # ~(a & b) = ~a | ~b
            return Or(push_negations(Not(inner.left)),
                      push_negations(Not(inner.right)))
        if isinstance(inner, Or):
            # ~(a | b) = ~a & ~b
            return And(push_negations(Not(inner.left)),
                       push_negations(Not(inner.right)))
        raise TypeError(f"Unexpected inside Not: {type(inner).__name__}")
    raise TypeError(f"Unknown formula type: {type(f).__name__}")


# --- Step 4: Distribute | over & ---

def distribute(f):
    """
    Distribute disjunction over conjunction:
        a | (b & c)  ===>  (a | b) & (a | c)
        (a & b) | c  ===>  (a | c) & (b | c)
    Applied recursively until no more distribution is possible.
    """
    if isinstance(f, (Atom, Top, Bot)):
        return f
    if isinstance(f, Not):
        # By the time we get here, f should be in NNF, so the inner is an Atom.
        return f
    if isinstance(f, And):
        return And(distribute(f.left), distribute(f.right))
    if isinstance(f, Or):
        l = distribute(f.left)
        r = distribute(f.right)
        if isinstance(l, And):
            return And(distribute(Or(l.left, r)), distribute(Or(l.right, r)))
        if isinstance(r, And):
            return And(distribute(Or(l, r.left)), distribute(Or(l, r.right)))
        return Or(l, r)
    raise TypeError(f"Unknown formula type: {type(f).__name__}")


# --- Final step: extract clauses from a CNF-shaped formula ---

def _collect_conjuncts(f):
    """Flatten nested Ands into a list of conjuncts."""
    if isinstance(f, And):
        return _collect_conjuncts(f.left) + _collect_conjuncts(f.right)
    return [f]


def _collect_disjuncts(f):
    """Flatten nested Ors into a list of disjuncts."""
    if isinstance(f, Or):
        return _collect_disjuncts(f.left) + _collect_disjuncts(f.right)
    return [f]


def _literal_of(f):
    """Convert a literal-shaped formula (Atom or ~Atom) into a (name, neg) tuple."""
    if isinstance(f, Atom):
        return (f.name, False)
    if isinstance(f, Not) and isinstance(f.f, Atom):
        return (f.f.name, True)
    raise TypeError(f"Not a literal: {f}")


def _clause_of(disjunction):
    """
    Convert a disjunction of literals (and possibly T/F) into a frozenset of literals.
    Returns None if the clause is a tautology (always true), so it can be dropped.
    """
    disjuncts = _collect_disjuncts(disjunction)
    literals = set()
    for d in disjuncts:
        if isinstance(d, Top):
            return None                       # whole clause is T  ->  drop
        if isinstance(d, Bot):
            continue                          # F contributes nothing
        lit = _literal_of(d)
        # Tautology check: if both p and ~p appear, the clause is always true.
        opposite = (lit[0], not lit[1])
        if opposite in literals:
            return None
        literals.add(lit)
    return frozenset(literals)


def to_cnf(f):
    """
    Convert formula `f` to CNF.

    Returns a frozenset of clauses, where each clause is a frozenset of literals
    (each literal a tuple (atom_name, is_negated)).

    Special cases:
        T  is represented as the empty CNF (frozenset()),
           because an empty conjunction is True.
        F  contains an empty clause,
           because an empty disjunction is False -> CNF is unsatisfiable.
    """
    f = eliminate_iff(f)
    f = eliminate_implies(f)
    f = push_negations(f)
    f = distribute(f)

    conjuncts = _collect_conjuncts(f)
    clauses = set()
    for c in conjuncts:
        if isinstance(c, Top):
            continue                          # T is the identity for &
        if isinstance(c, Bot):
            return frozenset({frozenset()})   # F poisons the whole CNF
        clause = _clause_of(c)
        if clause is None:
            continue                          # tautological clause, drop it
        clauses.add(clause)
    return frozenset(clauses)


# --- Pretty printing for debugging ---

def cnf_to_string(cnf):
    """Render a CNF in human-readable form for debugging and reports."""
    if not cnf:
        return "T"
    parts = []
    for clause in cnf:
        if not clause:
            parts.append("F")
            continue
        lits = []
        for (name, neg) in clause:
            lits.append(f"~{name}" if neg else name)
        parts.append("(" + " | ".join(sorted(lits)) + ")")
    return " & ".join(sorted(parts))
