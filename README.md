# 409 CFG

Convert a context-free grammar to Chomsky Normal Form (CNF) and view each
conversion step.

## Run

Use Python 3.14, 64-bit. No extra packages needed to run the app.
Double-click start_web.bat for the browser view, or run from this folder:

    python3.14 web.py

1. Paste a grammar or load an example.
2. Click Convert grammar to run the conversion and check the result.
3. Click a numbered step to see the rules, changes, and explanation.
4. Click Save CNF to download final CNF as a .cfg file.

Save input saves your editor text. Clear clears the workspace.
Editing input clears old results.
Keep the launch window open while using the browser. Close the window or press Ctrl+C to stop.

The desktop view is still available through start_gui.bat or python3.14 gui.py.
Use Run and View step there. The desktop view needs Tkinter and includes Help.
Both views use the same Python conversion pipeline.

## Grammar input

    V = {S}
    Sigma = {a, b}
    Start = S
    S -> aSb | epsilon

V lists variables, Sigma lists terminals, and Start names the start variable.
Separate alternatives with |. Use epsilon for the empty word.
Declarations are optional, so S -> aSb | epsilon works on its own.

Use spaces when names could be confused: A B means two symbols; AB can be one
declared name. A terminal such as id counts as one symbol.

For saved command-line inputs, you can also use [JSON](examples/02_start_on_rhs.json).
JSON fields are variables, terminals, start, and productions. Each production has
lhs and an rhs array; an empty array [] means epsilon.

## Command line

    python3.14 main.py examples/02_start_on_rhs.json --save-result final_cnf.cfg
    python3.14 main.py --demo
    python3.14 main.py --check-cnf final_cnf.cfg --source examples/02_start_on_rhs.json

Conversions show all eight stages and final CNF checks. Exit codes: 0 for
success, 1 for failed conversion or checks, and 2 for input or command errors.

## Tests

    python3.14 -m unittest discover -s tests -v
    python3.14 tools/check_conversion.py

Desktop tests need Tkinter and a display. Language comparisons check words up to
a fixed length and do not prove full equivalence. See [Integration and testing](INTEGRATION.md)
for role-specific commands and test details.

## Editing the browser view

TypeScript handles interaction in web/src/app.ts. CSS styles are in web/styles.css.
The built JavaScript is included, so Node.js is only needed for development:

    cd web
    npm ci
    npm run build
    npm run test:browser

The browser tests use an installed Microsoft Edge browser. To use another Chromium
browser, set CFG_BROWSER to the browser executable path before running the tests.

## Team

| Member | Responsibilities |
| --- | --- |
| Matt Lawrence | Roles 1 and 4: input, start setup, integration, validation, testing lead, docs, and demo |
| Steven Yang | Role 2: epsilon and unit removal; testing support |
| Devin Finn | Role 3: useless symbols, terminal replacement, and binary rules; testing support |

## Guides and deliverables

- [Integration and testing](INTEGRATION.md), [demo guide](DEMO.md), and [input walkthrough](STUDENT1_WALKTHROUGH.md).
- [Team report and contribution statement](docs/).
- [Example inputs](examples/), [complete runs](sample_runs/), and [saved final grammars](examples/final_cnf/).

## Rebuild the submission ZIP

Refresh the saved runs and rebuild the package:

    python3.14 tools/generate_evidence.py
    python3.14 tools/package_handoff.py

The finished package is Option1_CFG_CNF_Submission.zip.
