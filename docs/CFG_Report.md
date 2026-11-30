# CFG to Chomsky Normal Form

Matt Lawrence, Steven Yang, and Devin Finn | ICSI 409 | November 30, 2026

## Goal and representation

Our program reads a context-free grammar, converts it to Chomsky Normal Form
(CNF), and shows the grammar after every major step. It has a command-line
version and a small Tkinter desktop window. Both use the same conversion pipeline.
An optional browser view adds TypeScript interaction and CSS styling. A local
Python server calls that same pipeline; no conversion algorithm is duplicated.
Built JavaScript is included, so Node.js is only needed for browser development.
The final allowed rules are A -> B C and A -> a, plus start -> epsilon when the
original language contains the empty word. The start never appears on a right side.

The shared Grammar object stores variables, terminals, productions, and a start
variable. A Production has one variable on its left side and a tuple of whole
symbol names on its right side. For example, ("A", "B") holds two symbols, while
("AB",) holds one. The empty tuple () represents epsilon. Frozen sets remove
duplicate rules, and frozen objects keep earlier snapshots unchanged.

Input uses classroom rules such as S -> aSb | epsilon. Optional declarations
specify V, Sigma, and Start. The command line also accepts JSON, where an RHS
is an array and [] means epsilon. Both readers build the same model. Validation
rejects overlapping variable/terminal names, undeclared symbols, an undeclared
start, and invalid left sides. Ambiguous compact rules need spaces between names.

## Start setup and simplification

The conversion follows the assignment order. First, prepare_start() checks
whether the start occurs on a right side. If it does, the program adds a fresh
start and one rule pointing to the old start. For S -> aSb | epsilon, that means
S_0 -> S. Fresh names are checked against both variables and terminals. An already
isolated start stays unchanged, even if it can produce epsilon.

Steven's epsilon-removal step finds rules whose symbols can disappear and adds
the alternatives created by omitting nullable occurrences. Repeated occurrences
are handled separately: removing either A in S -> A A B must include the shorter
possibilities. Epsilon is kept only for the current start when the original
language includes it. Indirect epsilon rules and cycles are included in the checks.

Unit removal follows chains of rules such as A -> B -> C. For each variable,
it collects reachable non-unit right sides, then drops the unit rules. A visited
set prevents cycles from looping forever. This also removes the temporary
S_0 -> S rule by copying S's non-unit rules to the new start. Integration fixes
to unit closure preserve Steven's epsilon algorithm and the shared model.

<!-- page -->

## Finishing CNF

Devin's remove_useless() finds productive variables first: variables that can
derive terminal words. It discards rules involving unproductive variables, then
finds reachable symbols in the remaining rules. That order matters because a
productive variable may only be reachable through an unusable production. Unused
terminals are removed too. For an empty language, the declared start remains,
with no productions and no terminals.

replace_terminals() leaves singleton terminal rules alone. For longer right
sides, it introduces a helper producing each terminal and reuses that helper
throughout the grammar. For example, a helper T_1 -> a lets a longer rule use
T_1 in place of a. Each helper name skips existing variable and terminal names.

binarize() turns a long right side into a chain of binary rules. For example,
A -> B C D can become A -> B X_1 and X_1 -> C D. Rules of length two or less
stay unchanged. Since terminal replacement ran first, the new binary rules
contain only variables. Singleton terminals and the allowed start epsilon survive.

## Integration and final validation

run_pipeline() calls the five transformations in order and saves eight snapshots:
original, start setup, epsilon removal, unit removal, useless removal, terminal
replacement, binary splitting, and final candidate. Every function receives and
returns a Grammar. The pipeline rejects a wrong return type, changed prepared
start, or newly introduced terminal. Explicit partial mappings support focused
tests; normal runs connect all five actual team functions.

The CNF validator independently checks each final rule. It rejects unit rules,
non-start epsilon, terminals in binary rules, right sides longer than two, and
any occurrence of the start on a right side. With the original grammar supplied,
nullable analysis checks that epsilon was neither gained nor lost. Reports give
PASS or FAIL and identify offending rules. This validates shape and epsilon
membership; it does not claim to prove full language equivalence.

The CLI prints every snapshot and returns a nonzero status for failed conversion.
The GUI shows the original beside a selected step, starting with the final result.
Its feedback includes the start explanation and CNF check. Save result always
writes the final validated grammar, even when viewing an intermediate stage.
Editing input clears old results. Failed validation disables result saving and
leaves an existing output file untouched.

<!-- page -->

## Tests and demonstration

Three complete runs are saved with input and output under sample_runs/. Nullable
blocks accepts any a's followed by any b's, including empty. The recursive-start
example accepts matching counts of a's then b's, including empty. The whole-name
example accepts id (+ id)* and includes explicit unit productions. Together these
cover epsilon, units, fresh starts, mixed terminals, and long right sides. Final
grammars are also saved as classroom files under examples/final_cnf/.

tools/check_conversion.py compares all eight stages of those examples with their
known languages through six terminal tokens: 28, 4, and 3 words respectively.
The tests compare all saved valid fixtures at each stage through six tokens.
The helper computes a fixed point over terminal words within the length limit,
so cycles do not require an arbitrary derivation-depth cutoff. Whole terminals
such as id count as one token rather than two characters.

The final Python 3.14.5 run passed 188 tests with no skips, including desktop and API tests.
The normal test suite includes 250 deterministic generated full conversions.
Every snapshot is compared with its source through three tokens, and checks
also enforce the expected intermediate rule conditions. Another generated set
tests Steven's two simplification steps directly. His role runner has 27 checks;
Devin's has 28. Both use the real functions, and separate negative tests confirm
that None stubs, incorrect no-op functions, and broken adapters cannot pass.

Other cases cover repeated nullable variables, indirect epsilon, unit cycles
with and without exits, useless symbols, helper-name collisions, already-CNF
input, empty language, and epsilon-only language. CLI tests check errors and exit
statuses. Real Tkinter tests check all eight selectable stages, final saving,
stale-input invalidation, and failed conversion. Twelve Edge browser checks also
cover navigation, downloads, errors, stale responses, safe text, and mobile layout.
Reproducible commands and raw
results are listed in README.md, docs/DEVELOPMENT.md, and sample_runs/test_results.txt.
docs/DEMO.md gives a short demonstration each teammate can explain.

## Limitations

Finite word comparisons are useful bug checks, not an equivalence proof for all
lengths. A grammar can pass CNF shape checks while describing the wrong language;
the separate language tests address that risk only within their bounds. General
CFG equivalence is outside this program's scope.

Epsilon removal can generate exponentially many alternatives when a long rule
contains many nullable occurrences. The program targets small course examples;
it does not promise fast conversion for very large grammars or the smallest
possible CNF grammar. The GUI runs work on its main thread, so a large input may
temporarily stop responding. Tkinter needs a desktop display; the CLI works
without one. Running the app needs only Python 3.14's standard library. Rebuilding
the PDF documents uses the optional ReportLab and pypdf development packages.
