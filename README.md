# 409 CFG

Convert a context-free grammar to Chomsky Normal Form (CNF) and see each step.
Use Python 3.14, 64-bit. No extra packages needed to run the app.

## Run

Double-click start.bat, or run:

    python3.14 main.py --web

1. Paste a grammar or load an example.
2. Click Convert grammar.
3. Select a numbered step to see its rules and changes.
4. Use Save CNF to download the final result.

Save input saves your editor text. Clear resets the workspace. Editing input
clears old results. Keep the launch window open; press Ctrl+C there to stop.

For the desktop view with a Help menu:

    python3.14 main.py --gui

Both views use the same Python converter. The desktop view needs Tkinter.

## Grammar input

    V = {S}
    Sigma = {a, b}
    Start = S
    S -> aSb | epsilon

V lists variables, Sigma lists terminals, and Start names the start variable.
Use | between alternatives and epsilon for the empty word. Declarations are
optional, so S -> aSb | epsilon also works alone.

Use spaces when names could be confused: A B means two symbols; AB can be one
declared name. A terminal such as id counts as one symbol.

The command line also accepts [saved JSON inputs](examples/02_start_on_rhs.json).
Fields are variables, terminals, start, and productions. Each production has
lhs and an rhs array; [] means epsilon.

## Command line

    python3.14 main.py --demo
    python3.14 main.py examples/02_start_on_rhs.json --save-result final_cnf.cfg
    python3.14 main.py --check-cnf final_cnf.cfg --source examples/02_start_on_rhs.json

Conversions show all eight stages and final checks. Exit codes are 0 for success,
1 for failed checks, and 2 for input or command errors. Use --help for all options.

## Tests

    python3.14 -m unittest discover -s tests -v
    python3.14 tools/check_conversion.py

Desktop tests need Tkinter and a display. Language comparisons cover words up to
a fixed length; they do not prove full equivalence.

## Team

| Member | Responsibilities |
| --- | --- |
| Matt Lawrence | Roles 1 and 4: input, start setup, integration, validation, testing lead, docs, and demo |
| Steven Yang | Role 2: epsilon and unit removal; testing support |
| Devin Finn | Role 3: useless symbols, terminal replacement, and binary rules; testing support |

## Guides and deliverables

- [Development and testing](docs/DEVELOPMENT.md): module contracts, checks, browser editing, and practice questions.
- [Demo](docs/DEMO.md): a short walkthrough with three examples.
- [Report and contributions](docs/), [saved runs](sample_runs/), and [final grammars](examples/final_cnf/).

Refresh the saved output and build the submission ZIP:

    python3.14 tools/generate_evidence.py
    python3.14 tools/package_submission.py

The package is Option1_CFG_CNF_Submission.zip.
