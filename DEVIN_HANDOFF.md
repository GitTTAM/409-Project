# Devin's CNF steps

Devin's implementation is connected in `cfg_toolkit/pipeline.py`.
The three functions live in `cfg_toolkit/cnf_transforms.py`:

```text
remove_useless(grammar: Grammar) -> Grammar
replace_terminals(grammar: Grammar) -> Grammar
binarize(grammar: Grammar) -> Grammar
```

They receive the shared, immutable grammar after Steven's epsilon/unit removal.
Keep the prepared start and its epsilon rule, avoid unit rules, and use fresh
helper names that do not collide with variables or terminals.

- `remove_useless`: productive variables first, reachable symbols second.
- `replace_terminals`: reuse one helper per terminal in longer right sides.
- `binarize`: make a binary chain for a right side longer than two symbols.

## Check a change

```powershell
python3.14 tools/check_role3.py
python3.14 -m unittest discover -s tests -v
```

The role runner checks seven grammars, four checks each: the three stages and
full conversion. All 28 run against Devin's real functions. They cover useless
symbols, long rules, whole terminal names, helper collisions, preserved epsilon,
empty language, and epsilon-only language. Normal tests also include generated
full conversions and checks that deliberately broken functions fail.

For focused inputs after Steven's stages, use `examples/for_devin/`.
Refresh them with `python3.14 tools/prepare_devin.py`.
**Save result** now saves final CNF; it no longer exports the intermediate handoff.
See [INTEGRATION.md](INTEGRATION.md) for the complete flow and Part 4 evidence.
