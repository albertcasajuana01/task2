# Belief Revision Engine

A propositional belief revision engine implementing the AGM framework
(Alchourrón, Gärdenfors, Makinson 1985), built for the 02180 Introduction
to Artificial Intelligence course at DTU.

## Authors

- Albert Casajuana
- Mariona Carrasco
- Sandro Fabbro

## Requirements

Python 3.8 or newer. No external dependencies.

## Project layout

```
.
├── belief_engine/
│   ├── __init__.py
│   ├── formula.py       # AST for propositional formulas
│   ├── parser.py        # String -> Formula parser
│   ├── cnf.py           # Conjunctive Normal Form conversion
│   ├── resolution.py    # Resolution-based entailment (no external libraries)
│   ├── belief_base.py   # BeliefBase class with AGM operations
│   └── repl.py          # Interactive prompt
└── tests/
    ├── __init__.py
    └── test_agm_postulates.py
```

## Running the interactive engine

From the project root:

```
python -m belief_engine.repl
```

Example session:

```
> add p 1
{ p [prio=1] }
> add p -> q 2
{ (p -> q) [prio=2], p [prio=1] }
> check q
Yes
> revise ~q 5
{ ~q [prio=5], (p -> q) [prio=2] }
> check q
No
```

## Running the AGM postulate tests

```
python -m tests.test_agm_postulates
```

This runs tests for Success, Inclusion, Vacuity, Consistency,
and Extensionality.

## Formula syntax

| Operator     | Symbol  |
|--------------|---------|
| Atom         | `p`, `q`, `foo` (any identifier) |
| True/False   | `T`, `F` |
| Negation     | `~phi`  |
| Conjunction  | `phi & psi` |
| Disjunction  | `phi \| psi` |
| Implication  | `phi -> psi` |
| Biconditional| `phi <-> psi` |
| Grouping     | `(phi)` |

Standard precedence: `~` > `&` > `|` > `->` > `<->`.

## Commands

| Command                            | Effect |
|------------------------------------|--------|
| `add <formula> [priority]`         | Add a formula (priority = 1 by default) |
| `expand <formula> [priority]`      | Same as `add` |
| `contract <formula>`               | AGM contraction |
| `revise <formula> [priority]`      | AGM revision (priority = 10 by default) |
| `check <formula>`                  | Test entailment |
| `consistent`                       | Test consistency of the base |
| `show`                             | Print the current base |
| `clear`                            | Empty the base |
| `help`                             | Print help |
| `quit`                             | Exit |
