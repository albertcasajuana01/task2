"""
Interactive Read-Eval-Print Loop for the belief revision engine.

Run from the project root with:
    python -m belief_engine.repl

Commands:
    add     <formula> [priority]   add a formula with optional priority (default 1)
    expand  <formula> [priority]   alias of add
    contract <formula>             AGM contraction
    revise  <formula> [priority]   AGM revision (default priority 10)
    check   <formula>              ask: is this formula entailed?
    consistent                     check whether the base is consistent
    show                           print the current belief base
    clear                          empty the belief base
    help                           print this message
    quit                           exit
"""

from .parser import parse
from .belief_base import BeliefBase


HELP = __doc__


def _parse_command(line):
    """
    Split a line into (command, formula_string, priority).
    Examples:
        'add p -> q 5'        -> ('add', 'p -> q', 5)
        'revise ~q'           -> ('revise', '~q', None)
        'show'                -> ('show', None, None)
    """
    line = line.strip()
    if not line:
        return (None, None, None)
    parts = line.split(None, 1)
    cmd = parts[0].lower()
    rest = parts[1] if len(parts) > 1 else ""

    if cmd in {"show", "clear", "consistent", "help", "quit", "exit"}:
        return (cmd, None, None)

    if not rest:
        return (cmd, None, None)

    # See if the last whitespace-separated token is an integer (priority).
    tokens = rest.rsplit(None, 1)
    if len(tokens) == 2:
        try:
            prio = int(tokens[1])
            return (cmd, tokens[0], prio)
        except ValueError:
            pass
    return (cmd, rest, None)


def repl():
    B = BeliefBase()
    print("Belief Revision Engine. Type 'help' for commands, 'quit' to exit.")
    while True:
        try:
            line = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        cmd, arg, prio = _parse_command(line)

        if cmd is None:
            continue

        try:
            if cmd in {"quit", "exit"}:
                break

            elif cmd == "help":
                print(HELP)

            elif cmd == "show":
                print(B)

            elif cmd == "clear":
                B = BeliefBase()
                print("Belief base cleared.")

            elif cmd == "consistent":
                print("Yes" if B.is_consistent() else "No")

            elif cmd in {"add", "expand"}:
                if arg is None:
                    print("Usage: add <formula> [priority]")
                    continue
                B.expand(parse(arg), priority=prio if prio is not None else 1)
                print(B)

            elif cmd == "contract":
                if arg is None:
                    print("Usage: contract <formula>")
                    continue
                B.contract(parse(arg))
                print(B)

            elif cmd == "revise":
                if arg is None:
                    print("Usage: revise <formula> [priority]")
                    continue
                B.revise(parse(arg), priority=prio if prio is not None else 10)
                print(B)

            elif cmd == "check":
                if arg is None:
                    print("Usage: check <formula>")
                    continue
                ok = B.entails(parse(arg))
                print("Yes" if ok else "No")

            else:
                print(f"Unknown command: {cmd!r}. Type 'help' for the list.")

        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    repl()
