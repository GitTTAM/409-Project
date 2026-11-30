"""Check the JSON commands, saved output, and readable errors users will see."""

from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

from cfg_toolkit import prepare_start, read_grammar
from cfg_toolkit.cli import main
from cfg_toolkit.pipeline import run_pipeline


ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def run_cli(self, *arguments, text=None):
        """Run the real entry point and capture output for assertions."""
        return subprocess.run(
            [sys.executable, "main.py"] + list(arguments),
            cwd=str(ROOT),
            input=text,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )

    def test_three_demo_runs_display_every_stage_and_final_check(self):
        completed = self.run_cli("--demo")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout.count("1. Original grammar"), 3)
        self.assertEqual(completed.stdout.count("2. New-start handling"), 3)
        for title in (
            "remove epsilon",
            "remove unit",
            "remove useless",
            "replace terminals",
            "split long",
        ):
            self.assertEqual(completed.stdout.count(title), 3)
        self.assertEqual(completed.stdout.count("8. Final CNF candidate"), 3)
        self.assertEqual(completed.stdout.count("CNF checks: PASS"), 3)
        self.assertEqual(completed.stdout.count("Conversion status: COMPLETE"), 3)
        self.assertNotIn("Pending:", completed.stdout)
        self.assertIn("S_0 -> S", completed.stdout)

    def test_single_grammar_and_prepared_file_roundtrip(self):
        source = ROOT / "examples" / "02_start_on_rhs.json"
        with tempfile.TemporaryDirectory(dir=str(ROOT)) as folder:
            target = Path(folder) / "prepared.json"
            completed = self.run_cli(str(source), "--save-prepared", str(target))
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(
                read_grammar(target), prepare_start(read_grammar(source)).grammar
            )

    def test_result_export_is_valid_final_cnf(self):
        source = ROOT / "examples" / "02_start_on_rhs.json"
        with tempfile.TemporaryDirectory(dir=str(ROOT)) as folder:
            target = Path(folder) / "final_cnf.json"
            result = self.run_cli(str(source), "--save-result", str(target))
            self.assertEqual(result.returncode, 0, result.stderr)
            expected = run_pipeline(read_grammar(source)).snapshots[-1].grammar
            self.assertEqual(read_grammar(target), expected)
            self.assertIn("CNF checks: PASS", result.stdout)
            self.assertNotIn("Pending:", result.stdout)
            self.assertIn("Saved final CNF grammar", result.stdout)

    def test_result_export_cannot_overwrite_input(self):
        with tempfile.TemporaryDirectory(dir=str(ROOT)) as folder:
            target = Path(folder) / "input.json"
            original = (ROOT / "examples" / "02_start_on_rhs.json").read_bytes()
            target.write_bytes(original)
            result = self.run_cli(str(target), "--save-result", str(target))
            self.assertEqual(result.returncode, 2)
            self.assertEqual(target.read_bytes(), original)

    def test_original_cannot_be_overwritten_by_prepared_output(self):
        with tempfile.TemporaryDirectory(dir=str(ROOT)) as folder:
            target = Path(folder) / "input.json"
            original = (ROOT / "examples" / "02_start_on_rhs.json").read_bytes()
            target.write_bytes(original)
            completed = self.run_cli(str(target), "--save-prepared", str(target))
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(target.read_bytes(), original)
            self.assertIn("must not overwrite", completed.stderr)

    def test_json_stdin(self):
        text = (ROOT / "examples" / "03_multichar_unit.json").read_text(
            encoding="utf-8"
        )
        completed = self.run_cli("--stdin", text=text)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn('Term -> "id"', completed.stdout)

    def test_bad_input_is_readable_and_never_claims_success(self):
        for arguments in (
            ("examples/invalid/undeclared_symbol.json",),
            ("does-not-exist.json",),
        ):
            with self.subTest(arguments=arguments):
                completed = self.run_cli(*arguments)
                self.assertEqual(completed.returncode, 2)
                self.assertIn("Input/output error:", completed.stderr)
                self.assertNotIn("Traceback", completed.stderr)
                self.assertNotIn(
                    "Matt Lawrence (grammar input): COMPLETE", completed.stdout
                )

    def test_cnf_valid_invalid_and_source_comparison_exit_codes(self):
        good = self.run_cli("--check-cnf", "examples/04_already_cnf.json")
        bad = self.run_cli("--check-cnf", "examples/03_multichar_unit.json")
        epsilon_lost = self.run_cli(
            "--check-cnf",
            "examples/04_already_cnf.json",
            "--source",
            "examples/05_cnf_with_epsilon.json",
        )
        self.assertEqual(good.returncode, 0)
        self.assertIn("Structural checks only", good.stdout)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("UNIT_RULE", bad.stdout)
        self.assertEqual(epsilon_lost.returncode, 1)
        self.assertIn("EPSILON_MEMBERSHIP_CHANGED", epsilon_lost.stdout)

    def test_conflicting_and_incomplete_arguments_rejected(self):
        cases = (
            ("examples/04_already_cnf.json", "--demo"),
            ("--stdin", "--demo"),
            ("--source", "examples/04_already_cnf.json"),
            ("--demo", "--save-prepared", "out.json"),
            ("--save-prepared", "out.json"),
        )
        for arguments in cases:
            with self.subTest(arguments=arguments):
                self.assertEqual(self.run_cli(*arguments).returncode, 2)

    def test_help_and_module_entry_point(self):
        help_result = self.run_cli()
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("--save-prepared", help_result.stdout)
        self.assertIn("--web", help_result.stdout)
        self.assertIn("--gui", help_result.stdout)
        completed = subprocess.run(
            [sys.executable, "-m", "cfg_toolkit", "examples/07_epsilon_only.json"],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("S -> epsilon", completed.stdout)

    def test_browser_launcher_forwards_server_options(self):
        with patch("cfg_toolkit.web_server.main", return_value=0) as server:
            self.assertEqual(main(["--web"]), 0)
            server.assert_called_once_with([])
            server.reset_mock()
            self.assertEqual(main(["--web", "--port", "0", "--no-browser"]), 0)
            server.assert_called_once_with(["--port", "0", "--no-browser"])

    def test_desktop_launcher_calls_the_shared_app(self):
        desktop = Mock(return_value=0)
        with patch.dict(
            "sys.modules", {"cfg_toolkit.gui": SimpleNamespace(main=desktop)}
        ):
            self.assertEqual(main(["--gui"]), 0)
        desktop.assert_called_once_with()

    def test_missing_tkinter_gives_a_useful_fallback(self):
        errors = StringIO()
        with patch.dict("sys.modules", {"cfg_toolkit.gui": None}), redirect_stderr(
            errors
        ):
            self.assertEqual(main(["--gui"]), 2)
        self.assertIn("Tkinter is unavailable", errors.getvalue())
        self.assertIn("--web", errors.getvalue())

    def test_interface_options_cannot_silently_ignore_conversion_options(self):
        cases = (
            ("--gui", "--web"),
            ("--gui", "--demo"),
            ("--gui", "examples/04_already_cnf.json"),
            ("--gui", "--port", "123"),
            ("--gui", "--no-browser"),
            ("--web", "--format", "lecture"),
            ("--web", "--display", "lecture"),
            ("--web", "--save-result", "out.cfg"),
            ("--port", "123"),
            ("--no-browser",),
        )
        for arguments in cases:
            with self.subTest(arguments=arguments):
                completed = self.run_cli(*arguments)
                self.assertEqual(completed.returncode, 2)
                self.assertIn("error:", completed.stderr)

    def test_unicode_start_and_errors_survive_ascii_console(self):
        data = {
            "variables": ["\u0393"],
            "terminals": ["a"],
            "start": "\u0393",
            "productions": [
                {"lhs": "\u0393", "rhs": ["a", "\u0393"]},
                {"lhs": "\u0393", "rhs": []},
            ],
        }
        environment = dict(os.environ, PYTHONIOENCODING="ascii")
        with tempfile.TemporaryDirectory(dir=str(ROOT)) as folder:
            path = Path(folder) / "unicode.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "main.py", str(path)],
                cwd=str(ROOT),
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("\\u0393_0", completed.stdout)
            data["productions"][0]["rhs"] = ["\u03a9"]
            path.write_text(json.dumps(data), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "main.py", str(path)],
                cwd=str(ROOT),
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertIn("undeclared RHS symbols", completed.stderr)
            self.assertNotIn("Traceback", completed.stderr)


if __name__ == "__main__":
    unittest.main()
