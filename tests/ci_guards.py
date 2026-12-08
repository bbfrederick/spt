"""Prove CI's guarded suites ran rather than skipped: ``ci_guards.py REPORT...``.

The OCR, front-end and ``.exar1`` suites skip themselves when tesseract, node
or the archives are missing, and a skip reads like a pass in the summary. This
reads the junit reports the suite wrote and names the tests that must have
run. A sharded job writes one report per shard and a guard is only meaningful
over all of them, so it takes several reports and, with ``--expect``, refuses
a set that is missing one -- a shard that never reported would otherwise make
its share of the guarded tests vanish silently.
"""

from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from collections.abc import Callable, Sequence
from pathlib import Path

#: Each guard: which tests it covers, and what a skip among them would mean.
GUARDS: dict[str, tuple[Callable[[str, str], bool], str]] = {
    "OCR": (
        lambda c, n: c == "tests.test_pipeline" and n.startswith("test_ocr_"),
        "tesseract was not usable",
    ),
    "front end": (lambda c, n: c == "tests.test_frontend", "app.js was never executed"),
    ".exar1": (
        lambda c, n: c in ("tests.test_exar", "tests.test_exar_patch"),
        "the archives were not usable",
    ),
}


def cases(report: Path) -> list[tuple[str, str, bool]]:
    """Read the test cases from one junit report.

    Parameters
    ----------
    report : Path
        A report written by ``pytest --junit-xml``.

    Returns
    -------
    list[tuple[str, str, bool]]
        ``(classname, name, skipped)`` per test case.
    """
    root = ET.parse(report).getroot()
    return [
        (case.get("classname") or "", case.get("name") or "", case.find("skipped") is not None)
        for case in root.iter("testcase")
    ]


def check(reports: Sequence[Path], expected: int | None = None) -> list[str]:
    """Return one error line per guard that failed, empty when all held.

    Parameters
    ----------
    reports : Sequence[Path]
        Every report of the job, one per shard.
    expected : int or None, optional
        How many reports there must be; ``None`` accepts any number.

    Returns
    -------
    list[str]
        ``::error::`` lines; also prints a tally per guard.
    """
    errors = []
    if expected is not None and len(reports) != expected:
        errors.append(f"::error::expected {expected} shard reports, found {len(reports)}")
    every = [case for report in reports for case in cases(report)]
    for label, (match, why) in GUARDS.items():
        mine = [(name, skipped) for classname, name, skipped in every if match(classname, name)]
        skipped = [name for name, was_skipped in mine if was_skipped]
        print(f"{label}: {len(mine) - len(skipped)} ran, {len(skipped)} skipped")
        if not mine:
            errors.append(f"::error::no {label} tests were collected at all")
        elif skipped:
            errors.append(
                f"::error::{len(skipped)} {label} tests skipped, so {why}: {skipped[:5]}"
            )
    return errors


def main(argv: Sequence[str] | None = None) -> int:
    """Check the reports named on the command line.

    Parameters
    ----------
    argv : Sequence[str] or None, optional
        Arguments; ``sys.argv[1:]`` when ``None``.

    Returns
    -------
    int
        0 when every guard held, else 1.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("reports", nargs="*", type=Path)
    parser.add_argument("--expect", type=int, default=None, help="number of reports required")
    args = parser.parse_args(argv)
    errors = check(args.reports, args.expect)
    for line in errors:
        print(line)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
