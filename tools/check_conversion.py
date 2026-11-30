"""Compare three complete conversions with known languages and every saved step."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cfg_toolkit import read_document
from cfg_toolkit.cnf_validator import format_cnf_report
from cfg_toolkit.pipeline import run_pipeline
from tests.support import bounded_language


MAX_TOKENS = 6
CASES = (
    (
        "01_nullable_blocks.json",
        {
            ("a",) * a + ("b",) * b
            for a in range(MAX_TOKENS + 1)
            for b in range(MAX_TOKENS + 1 - a)
        },
    ),
    (
        "02_start_on_rhs.json",
        {("a",) * n + ("b",) * n for n in range(MAX_TOKENS // 2 + 1)},
    ),
    (
        "03_multichar_unit.json",
        {("id",) + ("+", "id") * n for n in range((MAX_TOKENS + 1) // 2)},
    ),
)


def main():
    print("Complete conversion checks | terminal words through six tokens")
    success = True
    for filename, expected in CASES:
        source = read_document(ROOT / "examples" / filename)
        result = run_pipeline(source)
        print("\n" + filename)
        for step in result.snapshots:
            actual = bounded_language(step.grammar, MAX_TOKENS)
            passed = actual == expected
            success = success and passed
            print(
                "  {}: {} ({} words)".format(
                    step.stage, "PASS" if passed else "FAIL", len(actual)
                )
            )
            if not passed:
                print("    Missing:", sorted(expected - actual))
                print("    Extra:", sorted(actual - expected))
        success = success and result.is_complete
        if result.cnf_report:
            print(format_cnf_report(result.cnf_report))
    print(
        "\nKnown-language and intermediate checks: " + ("PASS" if success else "FAIL")
    )
    print("A bounded comparison cannot prove equivalence for all word lengths.")
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
