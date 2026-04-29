"""
Tests verifying that our revision operator satisfies the eight AGM
rationality postulates of revision (Lecture 9, slide "AGM* Rationality
Postulates of Revision"):

    1. Closure         B * phi = Cn(B * phi)
    2. Success         phi in B * phi
    3. Inclusion       B * phi  subset of  B + phi
    4. Vacuity         If ~phi not in B, then B * phi = B + phi
    5. Consistency     B * phi is consistent if phi is consistent
    6. Extensionality  If (phi <-> psi) in Cn({}), then B * phi = B * psi
    7. Superexpansion  B * (phi & psi)  subset of  (B * phi) + psi
    8. Subexpansion    If ~psi not in B * phi, then
                       (B * phi) + psi  subset of  B * (phi & psi)

For belief BASES (rather than belief SETS), set inclusion and equality are
tested in terms of entailment:

    B1 subset of B2     iff   every formula in B1 is entailed by B2
    B1 = B2             iff   B1 subset of B2  and  B2 subset of B1

This is the right syntactic counterpart, because the AGM postulates are
formulated over deductively closed belief sets.

Run from the project root with:
    python -m tests.test_agm_postulates
"""

from belief_engine.parser import parse
from belief_engine.belief_base import BeliefBase
from belief_engine.resolution import entails, are_equivalent, is_consistent, is_tautology
from belief_engine.formula import Not, And


# --- Helpers ---

def make_base(*items):
    """Build a belief base. Each item is either 'formula' or ('formula', priority)."""
    B = BeliefBase()
    for item in items:
        if isinstance(item, tuple):
            B.expand(parse(item[0]), priority=item[1])
        else:
            B.expand(parse(item))
    return B


def revised(B, phi_str, priority=10):
    """Return a copy of B revised by the given formula."""
    new = B.copy()
    new.revise(parse(phi_str), priority=priority)
    return new


def expanded(B, phi_str, priority=10):
    """Return a copy of B expanded by the given formula."""
    new = B.copy()
    new.expand(parse(phi_str), priority=priority)
    return new


def base_subset(B1, B2):
    """
    True iff every formula in B1 is entailed by B2.
    This is the syntactic test for 'B1 is contained in B2 modulo Cn'.
    """
    return all(entails(B2.formulas(), f) for f in B1.formulas())


def base_equivalent(B1, B2):
    """True iff B1 and B2 entail exactly the same formulas (modulo Cn)."""
    return base_subset(B1, B2) and base_subset(B2, B1)


# ===== Postulate 1: CLOSURE =====
# B * phi = Cn(B * phi)
# For belief bases, this means the result is closed under entailment in the
# sense that any formula entailed by B*phi is treated as derivable from it.
# We test the non-trivial direction: a few "obvious consequences" should be
# entailed by B*phi.

def test_closure():
    print("--- 1. Closure: B*phi is closed under logical consequence ---")
    cases = [
        # (B, phi, list of consequences that should be entailed)
        (make_base('p', 'q'),                'r',    ['r', 'p', 'q', 'p & q', 'p | r']),
        (make_base(('p', 1), ('p -> q', 2)), '~q',   ['~q', 'p -> q', '~p']),
        (make_base('p'),                     '~p',   ['~p', '~p | q']),
    ]
    all_ok = True
    for B, phi_str, consequences in cases:
        Bnew = revised(B, phi_str)
        ok = all(Bnew.entails(parse(c)) for c in consequences)
        status = "OK" if ok else "FAIL"
        print(f"  [{status}] revise({B}, {phi_str}) entails all of {consequences}? {ok}")
        all_ok &= ok
    return all_ok


# ===== Postulate 2: SUCCESS =====
# phi in B * phi

def test_success():
    print("--- 2. Success: B*phi entails phi ---")
    cases = [
        (make_base('p', 'q'),                'r'),
        (make_base(('p', 1), ('p -> q', 2)), '~q'),
        (make_base('p', 'p -> q'),           '~p'),
        (make_base(),                        'p'),
        (make_base('p | q'),                 '~p & ~q'),
    ]
    all_ok = True
    for B, phi_str in cases:
        Bnew = revised(B, phi_str)
        ok = Bnew.entails(parse(phi_str))
        status = "OK" if ok else "FAIL"
        print(f"  [{status}] revise({B}, {phi_str}) entails {phi_str}? {ok}")
        all_ok &= ok
    return all_ok


# ===== Postulate 3: INCLUSION =====
# B * phi  subset of  B + phi

def test_inclusion():
    print("--- 3. Inclusion: B*phi is contained in B+phi ---")
    cases = [
        (make_base('p', 'q'),                'r'),
        (make_base(('p', 1), ('p -> q', 2)), '~q'),
        (make_base('p'),                     '~p'),
    ]
    all_ok = True
    for B, phi_str in cases:
        Bnew = revised(B, phi_str)
        Bplus = expanded(B, phi_str)
        ok = base_subset(Bnew, Bplus)
        status = "OK" if ok else "FAIL"
        print(f"  [{status}] revise({B}, {phi_str}) subset_of expand({B}, {phi_str})? {ok}")
        all_ok &= ok
    return all_ok


# ===== Postulate 4: VACUITY =====
# If ~phi not in B, then B * phi = B + phi.

def test_vacuity():
    print("--- 4. Vacuity: if ~phi not in B, then B*phi = B+phi ---")
    cases = [
        (make_base('p', 'q'),    'r'),
        (make_base('p -> q'),    'p'),
        (make_base('p | q'),     'p'),
    ]
    all_ok = True
    for B, phi_str in cases:
        phi = parse(phi_str)
        precondition = not B.entails(Not(phi))
        if not precondition:
            print(f"  [skip] {B} entails ~{phi_str}; precondition does not hold")
            continue
        Bnew = revised(B, phi_str)
        Bplus = expanded(B, phi_str)
        ok = base_equivalent(Bnew, Bplus)
        status = "OK" if ok else "FAIL"
        print(f"  [{status}] revise({B}, {phi_str}) == expand({B}, {phi_str})? {ok}")
        all_ok &= ok
    return all_ok


# ===== Postulate 5: CONSISTENCY =====
# B * phi is consistent if phi is consistent.

def test_consistency():
    print("--- 5. Consistency: if phi is consistent, B*phi is consistent ---")
    cases = [
        (make_base(('p', 1), ('p -> q', 2)),               '~q'),
        (make_base('p'),                                   '~p'),
        (make_base('p', 'q', 'r'),                         '~p & ~q'),
        (make_base(('p', 1), ('q', 1), ('p -> ~q', 5)),    'p & q'),
    ]
    all_ok = True
    for B, phi_str in cases:
        phi = parse(phi_str)
        if not is_consistent([phi]):
            print(f"  [skip] {phi_str} is itself inconsistent; postulate doesn't apply")
            continue
        Bnew = revised(B, phi_str)
        ok = Bnew.is_consistent()
        status = "OK" if ok else "FAIL"
        print(f"  [{status}] revise({B}, {phi_str}) consistent? {ok}")
        all_ok &= ok
    return all_ok


# ===== Postulate 6: EXTENSIONALITY =====
# If (phi <-> psi) in Cn({}), then B * phi = B * psi.

def test_extensionality():
    print("--- 6. Extensionality: equivalent inputs give equivalent results ---")
    cases = [
        (make_base('p', 'q'),                'r & s',    's & r'),
        (make_base(('p', 1), ('p -> q', 2)), '~q',       '~q | F'),
        (make_base('p'),                     'q | r',    'r | q'),
        (make_base('p'),                     '~~q',      'q'),
    ]
    all_ok = True
    for B, phi_str, psi_str in cases:
        phi, psi = parse(phi_str), parse(psi_str)
        if not are_equivalent(phi, psi):
            print(f"  [skip] {phi_str} and {psi_str} are not equivalent")
            continue
        B1 = revised(B, phi_str)
        B2 = revised(B, psi_str)
        ok = base_equivalent(B1, B2)
        status = "OK" if ok else "FAIL"
        print(f"  [{status}] revise({B}, {phi_str}) == revise({B}, {psi_str})? {ok}")
        all_ok &= ok
    return all_ok


# ===== Postulate 7: SUPEREXPANSION =====
# B * (phi & psi)  subset of  (B * phi) + psi

def test_superexpansion():
    print("--- 7. Superexpansion: B*(phi & psi) subset of (B*phi) + psi ---")
    cases = [
        # (B, phi, psi)
        (make_base('p'),                                 'q',     'r'),
        (make_base(('p', 1), ('p -> q', 2)),             '~q',    'r'),
        (make_base('p', 'q'),                            'r',     's'),
        (make_base(('p', 1), ('q', 2)),                  '~p',    '~q'),
    ]
    all_ok = True
    for B, phi_str, psi_str in cases:
        phi_and_psi = f"({phi_str}) & ({psi_str})"
        # Left:  B * (phi & psi)
        left = revised(B, phi_and_psi)
        # Right: (B * phi) + psi
        right = revised(B, phi_str)
        right.expand(parse(psi_str), priority=10)
        ok = base_subset(left, right)
        status = "OK" if ok else "FAIL"
        print(f"  [{status}] revise({B}, {phi_and_psi}) subset_of revise({B}, {phi_str}) + {psi_str}? {ok}")
        all_ok &= ok
    return all_ok


# ===== Postulate 8: SUBEXPANSION =====
# If ~psi not in B * phi, then (B * phi) + psi  subset of  B * (phi & psi).

def test_subexpansion():
    print("--- 8. Subexpansion: if ~psi not in B*phi, then (B*phi)+psi subset of B*(phi & psi) ---")
    cases = [
        (make_base('p'),                                 'q',     'r'),
        (make_base('p', 'q'),                            'r',     's'),
        (make_base(('p', 1), ('p -> q', 2)),             '~q',    'r'),
        (make_base(('p', 1), ('q', 1)),                  '~p',    'q'),
    ]
    all_ok = True
    for B, phi_str, psi_str in cases:
        phi_and_psi = f"({phi_str}) & ({psi_str})"
        # Check precondition: ~psi not in B * phi
        Bphi = revised(B, phi_str)
        if Bphi.entails(Not(parse(psi_str))):
            print(f"  [skip] revise({B}, {phi_str}) entails ~{psi_str}; precondition does not hold")
            continue
        # Left:  (B * phi) + psi
        left = Bphi.copy()
        left.expand(parse(psi_str), priority=10)
        # Right: B * (phi & psi)
        right = revised(B, phi_and_psi)
        ok = base_subset(left, right)
        status = "OK" if ok else "FAIL"
        print(f"  [{status}] (revise({B}, {phi_str}) + {psi_str}) subset_of revise({B}, {phi_and_psi})? {ok}")
        all_ok &= ok
    return all_ok


# --- Run them all ---

def run_all():
    print("=" * 70)
    print("AGM RATIONALITY POSTULATE TESTS (8 postulates)")
    print("=" * 70)
    results = {
        "1. Closure":         test_closure(),
        "2. Success":         test_success(),
        "3. Inclusion":       test_inclusion(),
        "4. Vacuity":         test_vacuity(),
        "5. Consistency":     test_consistency(),
        "6. Extensionality":  test_extensionality(),
        "7. Superexpansion":  test_superexpansion(),
        "8. Subexpansion":    test_subexpansion(),
    }
    print()
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for name, ok in results.items():
        print(f"  {name:25s}  {'PASS' if ok else 'FAIL'}")
    if all(results.values()):
        print("\nAll 8 postulates satisfied.")
    else:
        print("\nSome postulates failed.")


if __name__ == "__main__":
    run_all()
