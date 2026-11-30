# Quick demo

Run commands from the project folder with Python 3.14. Allow about five minutes.

## Show a conversion

Double-click start.bat or run:

    python3.14 main.py --web

1. Load the recursive example and click Convert grammar.
2. Show the final PASS, then select start setup. S appears on a right side, so
   S_0 -> S is added.
3. Select epsilon removal, then unit removal. The temporary unit rule disappears
   while S_0 keeps epsilon.
4. Show terminal replacement and binary splitting. Point out added/removed rules.
5. Save CNF while viewing an earlier step: the download still holds the final CNF.
6. Edit the input to show that old results clear.

For the desktop view, use python3.14 main.py --gui. Its Help menu includes the
walkthrough and practice questions. Both views use the same Python pipeline.

Matt explains input, start setup, integration, and final validation. Steven
explains epsilon/unit removal. Devin explains useless symbols and the final
terminal/binary transformations. Steven and Devin also support testing.

## Show three complete runs

    python3.14 main.py --demo
    python3.14 tools/check_conversion.py

| Input under examples/ | Demonstrates | Expected language |
| --- | --- | --- |
| 01_nullable_blocks.json | Epsilon rules, indirectly nullable start, unit cleanup | Any a's followed by any b's, including empty |
| 02_start_on_rhs.json | Recursive nullable start, fresh start, long rules | Equal counts of a's then b's, including empty |
| 03_multichar_unit.json | Unit rules, whole token id, mixed/long rules | id, id + id, id + id + id, ... |

Each run prints all eight stages and final checks. The known-language checker
compares each stage through six tokens. id counts as one token.

## Show failures being caught

    python3.14 main.py --check-cnf examples/03_multichar_unit.json
    python3.14 main.py examples/practice/ambiguous.cfg

The first returns 1 and identifies invalid CNF rules. The second returns 2 with
the input line and a spacing hint. Run the full suite with:

    python3.14 -m unittest discover -s tests -v

## Submission

Option1_CFG_CNF_Submission.zip contains the source, README, examples, tests,
complete outputs, three-page report, and one-page contribution statement.
See [DEVELOPMENT.md](DEVELOPMENT.md) for rebuilding. Saved final grammars are in
[examples/final_cnf](../examples/final_cnf/); runs and logs are in
[sample_runs](../sample_runs/). The personal Word write-up stays outside the ZIP.

CNF shape checks and short-word comparisons do not prove full language equivalence.
