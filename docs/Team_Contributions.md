# Team contribution statement

CFG to Chomsky Normal Form | ICSI 409 | November 30, 2026

## Matt Lawrence - Roles 1 and 4

Grammar input and representation; classroom/JSON readers; validation of symbols
and productions; original-grammar display; fresh-start handling. Integration
of the team modules, unit-closure fixes, CNF validator, CLI and GUI wiring,
intermediate/final output, test infrastructure, saved runs, report, and demo guide.
Optional TypeScript/CSS browser view with the same Python converter and browser tests.
Matt leads final integration and testing.

Main files: cfg_toolkit/model.py, grammar_io.py, lecture.py, document_io.py,
start_symbol.py, pipeline.py, cnf_validator.py, cli.py, gui.py, gui_support.py,
learning.py, web_server.py, web.py, web/; tests/, tools/, README.md, INTEGRATION.md, DEMO.md, docs/.

## Steven Yang - Role 2; testing support for Role 4

Epsilon-production and unit-production removal in the shared grammar model;
epsilon-cycle test case and simplification work. Matt's integration review fixed
unit closure and restored the full stage checks. Steven supports testing and
review of simplification behavior.

Main files: cfg_toolkit/simplify_grammar.py and tests/role2_contract.py.
Related commits: 3078cee and c0da442.

## Devin Finn - Role 3; testing support for Role 4

Useless-symbol removal, terminal replacement in longer right sides, and binary
rule conversion. Connected all three transformations to the common pipeline.
Devin supports testing and review of the final CNF stages.

Main files: cfg_toolkit/cnf_transforms.py and cfg_toolkit/pipeline.py.
Related commit: d05b49f.

## Shared testing and review

Role 4 is led by Matt, with Steven and Devin helping review their stages and
test cases. Reproducible test output is in sample_runs/. Each teammate should
be ready to explain their functions, an example transformation, and a failing
test. Source history and saved test results accompany the submission.
