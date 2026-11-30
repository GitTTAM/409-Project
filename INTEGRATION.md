# How the parts fit

All five transformations are connected. Use Python 3.14, 64-bit.
The CLI, desktop GUI, and browser view call `run_pipeline()`; all three use the same conversion algorithms.

## Conversion order

| Stage | Function | Owner |
| --- | --- | --- |
| 1. Original | `loads_lecture()` / `read_document()` | Matt Lawrence |
| 2. Start setup | `prepare_start()` | Matt Lawrence |
| 3. Epsilon removal | `eliminate_ε_prods()` | Steven Yang |
| 4. Unit removal | `eliminate_unit_prods()` | Steven Yang; integration fixes by Matt |
| 5. Useless symbols | `remove_useless()` | Devin Finn |
| 6. Terminals in long rules | `replace_terminals()` | Devin Finn |
| 7. Binary rules | `binarize()` | Devin Finn |
| 8. Final checks | `validate_cnf()` | Matt Lawrence |

`pipeline.py` saves a `Snapshot` at each stage. The CLI prints all eight.
The GUI starts on the final grammar; **View step** selects earlier snapshots.
The source grammar stays unchanged. **Save result** always saves the final,
validated grammar, even while an earlier step is selected.

## One grammar model

```python
from cfg_toolkit import Grammar, Production, loads_lecture
from cfg_toolkit.pipeline import run_pipeline

original = loads_lecture("S -> A A\nA -> a | epsilon")
result = run_pipeline(original)
for step in result.snapshots:
    print(step.stage, step.grammar)
assert result.is_complete
```

| Field | Meaning |
| --- | --- |
| `grammar.variables` | Frozen set of whole variable names |
| `grammar.terminals` | Frozen set of whole terminal names |
| `grammar.productions` | Frozen set of hashable `Production` objects |
| `grammar.start` | Start variable name |
| `rule.lhs` | One variable |
| `rule.rhs` | Tuple of whole names; `()` means epsilon |

`("A", "B")` has two symbols. `("AB",)` has one. The constructor checks declarations,
start membership, disjoint symbol sets, and rule references. Empty languages are
allowed. Both input readers return this model, so transforms do not parse text.

Make new collections and return `Grammar(variables, terminals, rules, start)`.
Keep the prepared start name and do not introduce terminals. Helpers must avoid
existing variable and terminal names. Returning the same grammar is fine when
nothing needs changing.

## Pipeline result

- `snapshots`: the grammars after the steps that ran.
- `pending`: any missing steps; empty in normal runs.
- `cnf_report`: final validation, or `None` if steps are missing.
- `is_complete`: all steps ran and final CNF checks passed.

`team_transforms()` registers all five real functions. For focused tests, an
explicit mapping replaces that registration. `{}` runs only input/start setup.
The pipeline stops at the first missing stage; it never substitutes a no-op.
Bad return types, changed starts, or added terminals raise an error.

For `S -> aSb | epsilon`, start setup adds `S_0 -> S`. Epsilon removal keeps the
empty word at `S_0`, then unit removal copies S's non-unit rules to `S_0`.
Devin's steps replace terminals inside longer rules and split long right sides.
Helper names `T_1`, `X_1`, etc. skip occupied names. Useless removal checks
productivity first, then reachability in the remaining grammar.

## Part 4 checklist

| Rubric item | Implementation and evidence |
| --- | --- |
| System integration (25) | All five real functions registered; eight snapshots; CLI/GUI use the same result. `tests/test_pipeline.py`, `tests/test_final_conversion.py` |
| CNF validator (25) | Checks binary variables, singleton terminals, start-only epsilon, start absent from RHS, and source epsilon membership. Positive/negative cases in `tests/test_cnf_validator.py` |
| Test cases (20) | 27 Role 2 checks, 28 Role 3 checks, 250 generated full conversions, cycles, repeated nullable symbols, whole names, name collisions, empty/epsilon-only languages, CLI and desktop tests |
| Correctness verification (15) | Every fixture snapshot compared through six tokens; generated snapshots through three; stage conditions and known-language checks. `sample_runs/conversion_checks.txt` |
| Documentation/demo (15) | README, this guide, `DEMO.md`, report, contribution statement, complete sample runs and screenshots |

This maps evidence to the rubric; it does not predict an instructor's score.

Final verification: November 30, 2026, Python 3.14.5 (64-bit), 185 tests passed
with no skips, including real desktop tests. The separate role runners passed
27 and 28 checks, and all three known-language conversion checks passed.
The browser view also passed 12 interaction checks in Microsoft Edge.

## Run the checks

```powershell
python3.14 -m unittest discover -s tests -v
python3.14 tools/check_role2.py
python3.14 tools/check_role3.py
python3.14 tools/check_conversion.py
```

Role runners use actual functions, expected intermediate grammars, and language
comparisons. Separate tests make sure `None` stubs and incorrect no-op functions
fail. `tests/support.py` computes all terminal words within the chosen token limit
until a fixed point; it does not stop at an arbitrary derivation depth.

`check_conversion.py` compares three complete runs with known languages through
six tokens: `a* b*`, matching counts of a/b, and `id (+ id)*`.
`nullable_variables()` and `derives_epsilon()` also work with indirect rules/cycles.

Final validation permits `A -> B C`, `A -> a`, and start epsilon only when the
source includes epsilon. It does not establish equivalence for every word.
A wrong grammar can still have valid CNF shapes; language tests are separate.

## Files to extend

The browser view starts with `python3.14 web.py` or `start_web.bat`.
`cfg_toolkit/web_server.py` serves three fixed assets and the local conversion
endpoint. It calls the real parser and pipeline, then returns all eight snapshots
and the final report as JSON. It binds only to 127.0.0.1.

`web/src/app.ts` handles stage selection, change highlights, errors, and downloads.
`web/styles.css` controls the layout and colors; `web/index.html` holds the page.
Intermediate changes are compared with the previous stage; final highlights
compare the complete conversion with the original. Save CNF always downloads
the final validated grammar. An edit cancels the pending request and clears results.

Built JavaScript is included under `web/assets/`, so running needs only Python.
For browser development, run `npm ci`, `npm run build`, and `npm run check` inside
`web/`. `npm run test:browser` uses an installed Edge browser and starts/stops its
own Python server. Set `CFG_BROWSER` to another Chromium executable if needed.
The browser log and desktop/mobile captures are in `sample_runs/`.

- New input: add a fixture under `examples/` and expected behavior in `tests/`.
- Conversion changes: edit the owning module and run its role runner plus the full suite.
- Saved evidence: `python3.14 tools/generate_evidence.py` refreshes runs and test logs.
- PDFs: `python3.14 tools/build_documents.py`; editable sources live in `docs/`.
- ZIP: `python3.14 tools/package_handoff.py` includes source, docs, tests, and outputs.

`examples/for_devin/` and `tools/prepare_devin.py` remain useful for testing just
the last three stages. They export the named `remove_units` snapshot, not final CNF.
See [DEVIN_HANDOFF.md](DEVIN_HANDOFF.md) for that focused interface.

## Branch review

Devin's `d05b49f` commit adds the three transformations and connects them to the
pipeline. It extends main's `7bb7263` integration of Steven's simplification.
`grammar-simplification` contains an older, separate draft with parser and
simplification stubs. Steven's later work in main uses the shared model and
supersedes that draft; merging it would add a second model and unused stubs.
Main and `matt-grammar-input` were at the same
commit before this final integration. Existing teammate commits are retained.
