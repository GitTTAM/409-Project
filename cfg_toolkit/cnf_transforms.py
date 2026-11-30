from cfg_toolkit.model import Grammar, Production


def remove_useless(grammar: Grammar) -> Grammar:
    # find variables that can produce a string of terminals.
    productive = set()
    while True:
        old_count = len(productive)
        for rule in grammar.productions:
            if all(s in grammar.terminals or s in productive for s in rule.rhs):
                productive.add(rule.lhs)
        if len(productive) == old_count:
            break

    # an unproductive start means the language is empty
    if grammar.start not in productive:
        return Grammar({grammar.start}, set(), set(), grammar.start)

    usable = grammar.terminals | productive
    candidates = []
    for rule in grammar.productions:
        if rule.lhs in productive and usable.issuperset(rule.rhs):
            candidates.append(rule)

    # follow only productive rules when checking reachability
    reachable = {grammar.start}
    kept_rules = set()
    used_terminals = set()
    while True:
        old_count = len(reachable)
        for rule in candidates:
            if rule.lhs in reachable:
                kept_rules.add(rule)
                for symbol in rule.rhs:
                    if symbol in grammar.variables:
                        reachable.add(symbol)
                    else:
                        used_terminals.add(symbol)
        if len(reachable) == old_count:
            break
    return Grammar(reachable, used_terminals, kept_rules, grammar.start)


def _fresh_names(grammar, prefix):
    # number helper variables in order, skipping names already in the grammar
    taken = grammar.variables | grammar.terminals
    number = 1
    while True:
        name = f"{prefix}_{number}"
        number += 1
        if name not in taken:
            yield name


def replace_terminals(grammar: Grammar) -> Grammar:
    variables = set(grammar.variables)
    rules = set()
    helpers = {}
    names = _fresh_names(grammar, "T")

    for rule in sorted(grammar.productions):
        if len(rule.rhs) < 2:
            rules.add(rule)
            continue

        right = []
        for symbol in rule.rhs:
            if symbol in grammar.terminals:
                # reuse one helper for every occurrence of the same terminal
                if symbol not in helpers:
                    helper = next(names)
                    helpers[symbol] = helper
                    variables.add(helper)
                    rules.add(Production(helper, (symbol,)))
                symbol = helpers[symbol]
            right.append(symbol)
        rules.add(Production(rule.lhs, tuple(right)))

    return Grammar(variables, grammar.terminals, rules, grammar.start)


def binarize(grammar: Grammar) -> Grammar:
    variables = set(grammar.variables)
    rules = set()
    names = _fresh_names(grammar, "X")

    for rule in sorted(grammar.productions):
        if len(rule.rhs) <= 2:
            rules.add(rule)
            continue

        # build a chain of binary rules and leave the last pair together
        left = rule.lhs
        for symbol in rule.rhs[:-2]:
            helper = next(names)
            variables.add(helper)
            rules.add(Production(left, (symbol, helper)))
            left = helper
        rules.add(Production(left, rule.rhs[-2:]))

    return Grammar(variables, grammar.terminals, rules, grammar.start)
