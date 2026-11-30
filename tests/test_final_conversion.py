"""Check the real conversion, every saved stage, and failures users could see."""

import io
from pathlib import Path
import random
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from cfg_toolkit import Grammar, Production, dumps_lecture, loads_lecture, read_document
from cfg_toolkit import cli
from cfg_toolkit.cnf_transforms import remove_useless, replace_terminals, binarize
from cfg_toolkit.pipeline import STAGES, run_pipeline
from tests.role3_contract import EXAMPLES, make_suite
from tests.support import bounded_language


ROOT = Path(__file__).resolve().parents[1]


class FinalConversionTests(unittest.TestCase):
    def test_real_devin_functions_pass_all_28_contract_checks(self):
        output = io.StringIO()
        result = unittest.TextTestRunner(stream=output).run(
            make_suite(remove_useless, replace_terminals, binarize)
        )
        self.assertEqual(result.testsRun, 4 * len(EXAMPLES))
        self.assertTrue(result.wasSuccessful(), output.getvalue())
        self.assertFalse(result.skipped)

    def test_every_saved_example_converts_and_preserves_words_at_every_step(self):
        for path in sorted((ROOT / "examples").rglob("*")):
            if (
                path.suffix not in (".json", ".cfg")
                or "invalid" in path.parts
                or path.name == "ambiguous.cfg"
            ):
                continue
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                source = read_document(path)
                original_text = dumps_lecture(source)
                expected = bounded_language(source, 6)
                result = run_pipeline(source)
                self.assertTrue(result.is_complete, result.cnf_report)
                self.assertEqual(len(result.snapshots), 8)
                for step in result.snapshots:
                    self.assertEqual(
                        bounded_language(step.grammar, 6), expected, step.stage
                    )
                self.assertEqual(dumps_lecture(source), original_text)
                final = result.snapshots[-1].grammar
                self.assertEqual(run_pipeline(final).snapshots[-1].grammar, final)

    def test_250_generated_grammars_preserve_words_through_all_stages(self):
        generator = random.Random(4094)
        symbols = ("S", "A", "B", "a", "b")
        for number in range(250):
            source = Grammar(
                symbols[:3],
                symbols[3:],
                {
                    Production(
                        generator.choice(symbols[:3]),
                        tuple(
                            generator.choice(symbols)
                            for _ in range(generator.randrange(6))
                        ),
                    )
                    for _ in range(generator.randrange(12))
                },
                "S",
            )
            with self.subTest(number=number, grammar=dumps_lecture(source)):
                expected = bounded_language(source, 3)
                result = run_pipeline(source)
                self.assertTrue(result.is_complete, result.cnf_report)
                for step in result.snapshots:
                    self.assertEqual(
                        bounded_language(step.grammar, 3), expected, step.stage
                    )
                after_epsilon = result.snapshots[2].grammar
                self.assertTrue(
                    all(
                        r.rhs or r.lhs == after_epsilon.start
                        for r in after_epsilon.productions
                    )
                )
                after_units = result.snapshots[3].grammar
                self.assertFalse(
                    any(
                        len(r.rhs) == 1 and r.rhs[0] in after_units.variables
                        for r in after_units.productions
                    )
                )
                after_useless = result.snapshots[4].grammar
                self.assertEqual(remove_useless(after_useless), after_useless)
                after_terminals = result.snapshots[5].grammar
                self.assertTrue(
                    all(
                        len(r.rhs) < 2 or set(r.rhs) <= after_terminals.variables
                        for r in after_terminals.productions
                    )
                )

    def test_helper_names_skip_both_variable_and_terminal_collisions(self):
        source = loads_lecture(
            "V = {S, A, X_1, T_2}\nSigma = {a, T_1, X_2}\nStart = S\n"
            "S -> a A X_1 A a\nA -> T_1 | X_2\nX_1 -> a\nT_2 -> a"
        )
        terminals = replace_terminals(source)
        self.assertIn(Production("T_3", ("a",)), terminals.productions)
        self.assertEqual(replace_terminals(terminals), terminals)
        final = binarize(terminals)
        self.assertIn("X_3", final.variables)
        self.assertNotIn("X_2", final.variables)
        self.assertEqual(binarize(final), final)
        self.assertEqual(bounded_language(final, 5), bounded_language(source, 5))

    def test_useless_pass_checks_reachability_after_productivity(self):
        source = loads_lecture("S -> a | A B\nA -> a\nB -> B")
        final = remove_useless(source)
        self.assertEqual(final, loads_lecture("S -> a"))

    def test_failed_conversion_has_nonzero_status_and_does_not_write_output(self):
        source = read_document(ROOT / "examples/03_multichar_unit.json")
        broken = run_pipeline(source, {stage: lambda g: g for stage, _ in STAGES})
        self.assertFalse(broken.is_complete)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "result.cfg"
            path.write_text("previous result", encoding="utf-8")
            with patch(
                "cfg_toolkit.cli.run_pipeline", return_value=broken
            ), redirect_stdout(io.StringIO()) as output:
                status = cli.main(
                    ["examples/03_multichar_unit.json", "--save-result", str(path)]
                )
            self.assertEqual(status, 1)
            self.assertEqual(path.read_text(encoding="utf-8"), "previous result")
            self.assertIn("CNF checks: FAIL", output.getvalue())
            self.assertIn("Conversion status: FAILED", output.getvalue())
            self.assertNotIn("Saved final", output.getvalue())

    def test_demo_cannot_hide_a_failed_conversion(self):
        source = read_document(ROOT / "examples/03_multichar_unit.json")
        broken = run_pipeline(source, {stage: lambda g: g for stage, _ in STAGES})
        with patch(
            "cfg_toolkit.cli.run_pipeline", return_value=broken
        ), redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--demo"]), 1)

    def test_partial_render_does_not_claim_final_success(self):
        partial = run_pipeline(loads_lecture("S -> a"), {})
        output = cli.render_result(partial)
        self.assertIn("Conversion status: INCOMPLETE", output)
        self.assertIn("Pending:", output)
        self.assertNotIn("CNF checks: PASS", output)


if __name__ == "__main__":
    unittest.main()
