# How the code fits together

Use Python 3.14, 64-bit. Run commands from the project folder unless noted.
main.py starts the browser with --web, the desktop with --gui, or a command-line
conversion with a grammar path. All three call the same run_pipeline() function.

## Conversion order

| Stage | Function | Owner |
| --- | --- | --- |
| 1. Original | loads_lecture() / read_document() | Matt Lawrence |
| 2. Start setup | prepare_start() | Matt Lawrence |
| 3. Epsilon removal | eliminate_ε_prods() | Steven Yang |
| 4. Unit removal | eliminate_unit_prods() | Steven Yang; integration fixes by Matt |
| 5. Useless symbols | remove_useless() | Devin Finn |
| 6. Terminals in long rules | replace_terminals() | Devin Finn |
| 7. Binary rules | binarize() | Devin Finn |
| 8. Final checks | validate_cnf() | Matt Lawrence |

The implementation lives in [cfg_toolkit](../cfg_toolkit/). pipeline.py saves a
Snapshot at each stage. Earlier grammars stay unchanged. Both interfaces let you
select an intermediate step; saving always uses the final validated grammar.
Editing input clears the previous result.

## Shared model and function contract

    from cfg_toolkit import loads_lecture
    from cfg_toolkit.pipeline import run_pipeline

    original = loads_lecture("S -> A A\nA -> a | epsilon")
    result = run_pipeline(original)
    assert result.is_complete
    for step in result.snapshots:
        print(step.stage, step.grammar)

| Field | Meaning |
| --- | --- |
| grammar.variables / grammar.terminals | Frozen sets of whole names |
| grammar.productions | Frozen set of hashable Production objects |
| grammar.start | Start variable name |
| rule.lhs | One variable |
| rule.rhs | Tuple of whole names; () means epsilon |

Each transformation accepts and returns a Grammar. Make new collections and
return Grammar(variables, terminals, rules, start). Keep the prepared start and
do not introduce terminals. Helper names must avoid existing variables and
terminals. Returning the same object is fine when nothing changes.

team_transforms() connects the five functions. An explicit mapping replaces those
defaults for focused tests; {} runs only input/start setup. A missing stage stops
the pipeline and marks it pending. Invalid return types, changed starts, and new
terminals raise errors. PipelineResult exposes snapshots, pending, cnf_report,
and is_complete. A complete result has no pending stages and passes final checks.

## Five things to be able to explain

| Question | Answer and code to read |
| --- | --- |
| Why does ("A", "B") differ from ("AB",)? | Two symbols versus one whole name. See model.py and tests/test_representation.py. |
| Why use () for epsilon? | It is a right side with zero symbols, not a terminal named epsilon. See grammar_io.py and lecture.py. |
| Why leave old objects unchanged? | Saved steps and the original remain reliable. See model.py and tests/test_pipeline.py. |
| When is a new start needed? | When the current start appears on a right side. prepare_start() adds a fresh S_0 -> S and avoids name collisions. See start_symbol.py. |
| How can a test catch a bad result? | Assert expected rules, stage conditions, and bounded languages. Running without an exception alone is insufficient. See tests/test_final_conversion.py and tests/role2_contract.py. |

The desktop Help menu also links explanations to the actual functions and tests.

## Testing and Part 4 evidence

    python3.14 -m unittest discover -s tests -v
    python3.14 tools/check_role2.py
    python3.14 tools/check_role3.py
    python3.14 tools/check_conversion.py

| Responsibility | Main evidence |
| --- | --- |
| Integration | Five real transformations, eight snapshots; test_pipeline.py and test_final_conversion.py |
| CNF validator | Binary variables, singleton terminals, start-only epsilon, isolated start, and source epsilon membership; test_cnf_validator.py |
| Test cases | 27 Role 2 checks, 28 Role 3 checks, repeated nullable symbols, cycles, whole names, name collisions, empty/epsilon-only languages, CLI, desktop, API, and browser cases |
| Correctness | Saved fixture snapshots through six tokens; 250 generated full conversions through three tokens; intermediate conditions and known-language checks |
| Documentation/demo | README, this guide, DEMO.md, report, contributions, complete runs and screenshots |

Final verification on November 30, 2026: Python 3.14.5 (64-bit), 188 tests passed
with no skips, plus 12 Edge browser checks. Role runners passed 27 and 28 checks
(these are also included in the Python suite). Three known-language checks passed.
Raw output lives in [sample_runs](../sample_runs/).

tests/support.py computes terminal words up to a token limit until a fixed point.
It does not impose an arbitrary derivation-depth limit. The known-language checker
uses a* b*, equal counts of a's then b's, and id (+ id)* through six tokens.
Separate negative tests reject None stubs and incorrect no-op transformations.

The validator checks CNF structure and epsilon membership. Bounded language
comparisons provide additional evidence; they do not prove equivalence at all
lengths. Epsilon removal may generate exponentially many alternatives.

## Browser development

[web/src/app.ts](../web/src/app.ts) handles interaction;
[web/styles.css](../web/styles.css) controls appearance.
cfg_toolkit/web_server.py binds to 127.0.0.1, serves three fixed assets, and calls
the shared parser/pipeline. It does not serve arbitrary project files.

Built JavaScript is included, so running needs only Python. To edit TypeScript,
run these commands inside web/:

    npm ci
    npm run build
    npm run check
    npm run test:browser

Browser tests start and stop their own server and use installed Microsoft Edge.
Set CFG_BROWSER to another Chromium executable if needed. They cover navigation,
downloads, errors, stale responses, safe text, and mobile layout. Logs and captures
are saved under sample_runs/.

## Refresh deliverables

    python3.14 tools/generate_evidence.py
    python3.14 tools/build_documents.py
    python3.14 tools/package_submission.py

Document export needs ReportLab and pypdf; see tools/build_documents.py.
The editable report and contribution sources are in docs/. Their exported versions
are included for submission. The ZIP excludes caches, dependencies, and personal
Word files. Add new fixtures under examples/ and expected behavior under tests/.
