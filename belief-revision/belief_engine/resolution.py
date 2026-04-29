"""
Resolution-based entailment for propositional logic.

Theory recap (from Lecture 9 / Lecture 10 in the course):

    A set of formulas B *entails* a formula phi   (written  B |= phi)
    iff every model of B is also a model of phi.

    This is equivalent to saying:
        B union {~phi}  is UNSATISFIABLE.

    We check unsatisfiability by RESOLUTION:
        Convert B union {~phi} to CNF.
        Repeatedly apply the resolution rule:
            from clauses  (A | p)  and  (B | ~p)
            derive        (A | B)
        If we ever derive the empty clause [], we have a contradiction
        -> the input was unsatisfiable -> B |= phi.
        If no new clauses can be derived, the input is satisfiable
        -> B does not entail phi.

We implement this directly, without external libraries, as required.
"""

from .formula import Not, And
from .cnf import to_cnf


def _resolve(c1, c2):
    """
    Apply the resolution rule to two clauses.
    Returns the set of all resolvents (one for each complementary pair),
    skipping any tautological resolvents.
    """
    resolvents = set()
    for lit in c1:
        complement = (lit[0], not lit[1])
        if complement in c2:
            # Build the resolvent: union minus the cancelling pair.
            new_clause = (c1 - {lit}) | (c2 - {complement})
            # Skip tautologies (clauses containing both p and ~p).
            atoms_pos = {a for (a, neg) in new_clause if not neg}
            atoms_neg = {a for (a, neg) in new_clause if neg}
            if atoms_pos & atoms_neg:
                continue
            resolvents.add(frozenset(new_clause))
    return resolvents


def _is_unsatisfiable(cnf):
    """
    Decide whether a CNF (frozenset of clauses) is unsatisfiable
    by exhaustive resolution.
    """
    # An empty CNF is satisfiable (it is just T).
    # A CNF containing the empty clause is immediately unsatisfiable.
    clauses = set(cnf)
    if frozenset() in clauses:
        return True
    if not clauses:
        return False

    # Saturate: keep generating resolvents until a fixed point or [] appears.
    while True:
        new_clauses = set()
        clause_list = list(clauses)
        for i in range(len(clause_list)):
            for j in range(i + 1, len(clause_list)):
                resolvents = _resolve(clause_list[i], clause_list[j])
                if frozenset() in resolvents:
                    return True
                new_clauses |= resolvents
        # If no resolvent is new, we have saturated -> satisfiable.
        if new_clauses.issubset(clauses):
            return False
        clauses |= new_clauses


def entails(belief_base, phi):
    """
    Return True iff the belief base entails the formula phi.

    Parameters
    ----------
    belief_base : iterable of Formula
        The current set of believed formulas.
    phi : Formula
        The formula we are testing for entailment.

    Method
    ------
    Build the conjunction of all formulas in belief_base together with ~phi,
    convert to CNF, and check unsatisfiability by resolution.
    """
    # Build CNF of (B1 & B2 & ... & Bn & ~phi) by unioning each piece's clauses.
    all_clauses = set()
    for f in belief_base:
        all_clauses |= to_cnf(f)
    all_clauses |= to_cnf(Not(phi))
    return _is_unsatisfiable(frozenset(all_clauses))


def is_consistent(belief_base):
    """Return True iff the belief base is consistent (i.e. has at least one model)."""
    all_clauses = set()
    for f in belief_base:
        all_clauses |= to_cnf(f)
    return not _is_unsatisfiable(frozenset(all_clauses))


def is_tautology(phi):
    """Return True iff phi is a tautology (true under every valuation)."""
    # phi is a tautology iff ~phi is unsatisfiable.
    return _is_unsatisfiable(to_cnf(Not(phi)))


def are_equivalent(phi, psi):
    """Return True iff phi and psi are logically equivalent."""
    # Equivalent iff each entails the other.
    return entails([phi], psi) and entails([psi], phi)
