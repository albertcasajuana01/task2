"""
Parser for propositional logic formulas.

Grammar (with standard precedence, weakest to strongest):

    iff      ::= implies ('<->' implies)*
    implies  ::= or     ('->'  or)*           (right-associative)
    or       ::= and    ('|'   and)*
    and      ::= not    ('&'   not)*
    not      ::= '~' not | atom
    atom     ::= IDENT | 'T' | 'F' | '(' iff ')'

Accepted syntax:
    Atoms:        identifiers like p, q, r, foo, bar1
    Constants:    T (true), F (false)
    Negation:     ~phi
    And:          phi & psi
    Or:           phi | psi
    Implies:      phi -> psi
    Iff:          phi <-> psi
    Parentheses:  (phi)

Examples:
    parse("p")                  -> Atom('p')
    parse("~p")                 -> Not(Atom('p'))
    parse("p & q")              -> And(Atom('p'), Atom('q'))
    parse("p -> (q & ~r)")      -> Implies(Atom('p'), And(Atom('q'), Not(Atom('r'))))
"""

from .formula import Atom, Top, Bot, Not, And, Or, Implies, Iff


# --- Tokenizer ---

def tokenize(s):
    """Split the input string into a list of tokens."""
    tokens = []
    i = 0
    while i < len(s):
        c = s[i]
        if c.isspace():
            i += 1
        elif c == "(":
            tokens.append("("); i += 1
        elif c == ")":
            tokens.append(")"); i += 1
        elif c == "~":
            tokens.append("~"); i += 1
        elif c == "&":
            tokens.append("&"); i += 1
        elif c == "|":
            tokens.append("|"); i += 1
        elif c == "-" and i + 1 < len(s) and s[i + 1] == ">":
            tokens.append("->"); i += 2
        elif c == "<" and s[i:i + 3] == "<->":
            tokens.append("<->"); i += 3
        elif c.isalpha() or c == "_":
            # An identifier (atom name). May contain letters, digits, underscores.
            j = i
            while j < len(s) and (s[j].isalnum() or s[j] == "_"):
                j += 1
            tokens.append(s[i:j])
            i = j
        else:
            raise ValueError(f"Unexpected character {c!r} at position {i} in {s!r}")
    return tokens


# --- Parser (recursive descent) ---

class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def eat(self, expected=None):
        tok = self.peek()
        if tok is None:
            raise ValueError("Unexpected end of input")
        if expected is not None and tok != expected:
            raise ValueError(f"Expected {expected!r}, got {tok!r}")
        self.pos += 1
        return tok

    # iff <- implies ('<->' implies)*    (left-associative)
    def parse_iff(self):
        left = self.parse_implies()
        while self.peek() == "<->":
            self.eat("<->")
            right = self.parse_implies()
            left = Iff(left, right)
        return left

    # implies <- or ('->' implies)?      (right-associative)
    def parse_implies(self):
        left = self.parse_or()
        if self.peek() == "->":
            self.eat("->")
            right = self.parse_implies()  # recurse for right-assoc
            return Implies(left, right)
        return left

    # or <- and ('|' and)*
    def parse_or(self):
        left = self.parse_and()
        while self.peek() == "|":
            self.eat("|")
            right = self.parse_and()
            left = Or(left, right)
        return left

    # and <- not ('&' not)*
    def parse_and(self):
        left = self.parse_not()
        while self.peek() == "&":
            self.eat("&")
            right = self.parse_not()
            left = And(left, right)
        return left

    # not <- '~' not | atom
    def parse_not(self):
        if self.peek() == "~":
            self.eat("~")
            return Not(self.parse_not())
        return self.parse_atom()

    # atom <- IDENT | 'T' | 'F' | '(' iff ')'
    def parse_atom(self):
        tok = self.peek()
        if tok is None:
            raise ValueError("Unexpected end of input while parsing atom")
        if tok == "(":
            self.eat("(")
            f = self.parse_iff()
            self.eat(")")
            return f
        if tok == "T":
            self.eat(); return Top()
        if tok == "F":
            self.eat(); return Bot()
        # Otherwise must be an identifier
        if tok in {"&", "|", "->", "<->", "~", ")"}:
            raise ValueError(f"Unexpected token {tok!r}")
        self.eat()
        return Atom(tok)


def parse(s):
    """Parse a string into a Formula object."""
    tokens = tokenize(s)
    if not tokens:
        raise ValueError("Empty input")
    p = _Parser(tokens)
    result = p.parse_iff()
    if p.pos != len(tokens):
        raise ValueError(f"Unexpected trailing tokens: {tokens[p.pos:]}")
    return result
