# Quick final demo

Use Python 3.14 from this folder. The demo takes about five minutes.

## Show the app

For the browser view, run `python3.14 web.py` or double-click `start_web.bat`.
Load an example and click Convert grammar. Select the numbered steps, show green
added rules and the removed-rules section, then use Save CNF. Final highlights
compare with the original grammar. Downloads use the final result even when an
earlier step is selected. Python performs every conversion; TypeScript and CSS
provide the browser interaction and layout. This view works without Node.js.

The desktop version is also available:

```powershell
python3.14 gui.py
```

1. Load **Recursive grammar**, then click **Run**.
2. Point out `CNF checks: PASS` and the source epsilon check.
3. Choose **2. New-start handling** under **View step**. Explain why `S_0 -> S` is added.
4. Choose epsilon removal, then unit removal. The temporary unit rule disappears,
   while `S_0` keeps epsilon.
5. Choose terminal replacement, binary rules, then the final candidate.
6. Save result as `demo_final.cfg`. Editing the input clears the old result.

Matt explains input/start and final checking; Steven explains epsilon/unit
removal; Devin explains useful symbols, terminal helpers, and binary chains.
Help has the input walkthrough and five practice questions.

## Show three complete runs

```powershell
python3.14 main.py --demo
python3.14 tools/check_conversion.py
```

| Input | What it demonstrates | Expected language |
| --- | --- | --- |
| `01_nullable_blocks.json` | Direct epsilon rules, indirect nullable start, unit cleanup | Any a's followed by any b's, including empty |
| `02_start_on_rhs.json` | Recursive nullable start, fresh start, length-three rules | Equal counts of a's then b's, including empty |
| `03_multichar_unit.json` | Unit rules, whole token `id`, mixed/long RHSs | `id`, `id + id`, `id + id + id`, ... |

The first two satisfy the epsilon requirement; the third has explicit unit rules.
The output shows all eight stages and final PASS. The known-language checker
compares all stages through six terminal tokens. `id` counts as one token.

## Show that failures get caught

```powershell
python3.14 main.py --check-cnf examples/03_multichar_unit.json
python3.14 main.py examples/practice/ambiguous.cfg
python3.14 -m unittest discover -s tests -v
```

The first command returns `1` and identifies invalid CNF rules.
The second returns `2` with an input line and spacing hint.
The test suite includes bad adapters and no-op transforms, so checking only
whether the program runs cannot produce a false pass.

## Files to submit

`Option1_CFG_CNF_Submission.zip` contains the program, README, examples, tests,
complete outputs, three-page report, and one-page contribution statement.
Editable document sources are in `docs/`. Saved final grammars are under
`examples/final_cnf/`; raw runs and verification logs are under `sample_runs/`.

The validator checks CNF structure and epsilon preservation. Short-word tests
add evidence; neither is a proof of equivalence for every possible word.
