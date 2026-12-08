"""The CI shard split must partition the suite and guard what it splits."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import ci_guards
import sharding


def _ids(count: int) -> list[str]:
    """Return ``count`` node ids spread over a few files, out of order.

    Parameters
    ----------
    count : int
        How many ids to make.

    Returns
    -------
    list[str]
        Node ids, deliberately not sorted.
    """
    return [f"tests/test_{i % 7}.py::test_case[{i}]" for i in reversed(range(count))]


@pytest.mark.parametrize("count", [1, 2, 3, 4])
def test_shards_partition_the_suite(count: int) -> None:
    ids = _ids(100)
    shards = [sharding.select(ids, index, count) for index in range(1, count + 1)]
    assert sorted(i for shard in shards for i in shard) == sorted(ids)
    assert max(map(len, shards)) - min(map(len, shards)) <= 1


def test_a_shard_keeps_collection_order() -> None:
    ids = _ids(30)
    chosen = sharding.select(ids, 2, 3)
    assert [i for i in ids if i in chosen] == chosen


def test_a_parametrized_run_is_spread_across_shards() -> None:
    # The corpus sweeps are one case per archive; consecutive cases must not
    # land on one shard, or that shard carries the whole sweep.
    ids = [f"tests/test_exar.py::test_sweep[{i:02d}]" for i in range(21)]
    counts = [len(sharding.select(ids, index, 3)) for index in (1, 2, 3)]
    assert counts == [7, 7, 7]


@pytest.mark.parametrize("spec", ["0/3", "4/3", "1/0", "x/3", "1", "1/3/2"])
def test_a_malformed_shard_is_refused(spec: str) -> None:
    with pytest.raises(ValueError):
        sharding.parse(spec)


def _report(path: Path, cases: list[tuple[str, str, bool]]) -> Path:
    """Write a minimal junit report of ``(classname, name, skipped)`` cases.

    Parameters
    ----------
    path : Path
        Where to write it.
    cases : list[tuple[str, str, bool]]
        The test cases.

    Returns
    -------
    Path
        ``path``.
    """
    suite = ET.Element("testsuite")
    for classname, name, skipped in cases:
        case = ET.SubElement(suite, "testcase", classname=classname, name=name)
        if skipped:
            ET.SubElement(case, "skipped")
    root = ET.Element("testsuites")
    root.append(suite)
    ET.ElementTree(root).write(path)
    return path


ALL_GUARDED = [
    ("tests.test_pipeline", "test_ocr_one", False),
    ("tests.test_frontend", "test_page", False),
    ("tests.test_exar", "test_read", False),
]


def test_guards_pass_when_every_suite_ran_across_shards(tmp_path: Path) -> None:
    reports = [
        _report(tmp_path / f"r{i}.xml", [case]) for i, case in enumerate(ALL_GUARDED, start=1)
    ]
    assert ci_guards.check(reports, expected=3) == []


def test_guards_fail_when_a_shard_report_is_missing(tmp_path: Path) -> None:
    reports = [_report(tmp_path / "r1.xml", ALL_GUARDED)]
    assert any("expected 3" in line for line in ci_guards.check(reports, expected=3))


def test_guards_fail_when_a_suite_skipped_or_vanished(tmp_path: Path) -> None:
    skipped = [("tests.test_pipeline", "test_ocr_one", True), *ALL_GUARDED[1:]]
    assert any("OCR" in line for line in ci_guards.check([_report(tmp_path / "a.xml", skipped)]))
    missing = ALL_GUARDED[:2]
    assert any(
        ".exar1" in line for line in ci_guards.check([_report(tmp_path / "b.xml", missing)])
    )
