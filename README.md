# 409 CFG

Convert a context-free grammar to Chomsky Normal Form. The CLI and desktop app
use the same conversion code and keep the grammar after every step.

## Run

Use **Python 3.14, 64-bit**. The app needs no extra packages.
Double-click **start_gui.bat**, or run from this folder:

```powershell
python3.14 gui.py
```

1. Paste grammar rules, or choose an example and click **Load example**.
2. Click **Run**. The right side shows the final CNF grammar and the checks.
3. Use **View step** to inspect any of the eight stages.
4. Click **Save result** to save final CNF as a `.cfg` file.

**Save input** saves editor text. **Clear** clears input and results.
Editing input clears old results. A failed conversion cannot be saved as final CNF.
Green marks new or changed rules; blue marks changed declarations.

![Grammar workspace](sample_runs/gui_workspace.png)

## Input

```text
V = {S}
Sigma = {a, b}
Start = S
S -> aSb | epsilon
```

`V` lists variables, `Sigma` lists terminals, and `Start` names the start.
`|` separates alternatives. `epsilon` or `ε` means the empty word.
For a quick example, just enter `S -> aSb | epsilon`; declarations are optional.

Use spaces if names could be confused: `A B` means two symbols; `AB` can be one
whole declared name. Terminals such as `id` also count as one symbol.
Errors explain what to fix and highlight an input line when available.

## Command line

```powershell
python3.14 main.py examples/lecture/03_matching.cfg --save-result final_cnf.cfg
python3.14 main.py --demo
python3.14 main.py --check-cnf final_cnf.cfg --source examples/lecture/03_matching.cfg
```

Each conversion prints all eight grammars, final CNF checks, and completion status.
Exit status is `0` for success, `1` for failed or incomplete conversion/CNF checks,
and `2` for input or command errors. Failed conversion leaves existing output alone.

The CLI also reads JSON for saved fixtures. Its fields are `variables`, `terminals`,
`start`, and `productions`; each production has `lhs` and an `rhs` array of whole
names. `[]` is epsilon. See `examples/02_start_on_rhs.json`.
The GUI keeps classroom notation only. `--save-prepared` saves just start setup.

## Check it

```powershell
python3.14 -m unittest discover -s tests -v
python3.14 tools/check_role2.py
python3.14 tools/check_role3.py
python3.14 tools/check_conversion.py
```

The suite covers all modules, real desktop widgets, broken integrations, and
250 generated full conversions. Desktop tests skip if Tkinter or a display is
unavailable. Language comparisons check words up to a stated length; passing
CNF checks alone does not prove language equivalence.

## Team and files

| Member | Work | Main files |
| --- | --- | --- |
| Matt Lawrence | Roles 1 and 4: input, start setup, integration, validation, testing lead, docs/demo | `model.py`, `lecture.py`, `start_symbol.py`, `pipeline.py`, `cnf_validator.py`, CLI/GUI, tests and docs |
| Steven Yang | Role 2: epsilon and unit removal; testing support | `simplify_grammar.py`, Role 2 cases |
| Devin Finn | Role 3: useless symbols, terminals, binary rules; testing support | `cnf_transforms.py` |

Python modules are in `cfg_toolkit/`. See [INTEGRATION.md](INTEGRATION.md) for
interfaces and the Part 4 checklist, [DEMO.md](DEMO.md) for a short demo, and
[Matt's walkthrough](STUDENT1_WALKTHROUGH.md) for input/start practice.
**Help > Walkthrough** and **Help > Practice** open those lessons in the app.

Submission files:

- [Matt's Roles 1 and 4 write-up](Matt_Lawrence_Roles_1_and_4.docx).
- [Three-page report](docs/CFG_Report.pdf) and [editable report](docs/CFG_Report.md).
- [One-page contribution statement](docs/Team_Contributions.pdf).
- [Input and complete output runs](sample_runs/) and [saved final CNF files](examples/final_cnf/).

To refresh output and rebuild the submission ZIP:

```powershell
python3.14 tools/generate_evidence.py
python3.14 tools/build_documents.py
python3.14 tools/package_handoff.py
```

The PDF builder alone needs `reportlab` and `pypdf`; install with
`python3.14 -m pip install reportlab pypdf` if rebuilding PDFs.
The ZIP is `Option1_CFG_CNF_Submission.zip`.
