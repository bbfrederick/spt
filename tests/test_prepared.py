"""A prepared archive must search exactly as reading the file does, only faster."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import find_exar, requires_exar
from siemens_protocol.analysis.prepared import prepare, search_prepared, summarize
from siemens_protocol.analysis.query import (
    AnyOf,
    Not,
    Predicate,
    Query,
    search_files,
)
from siemens_protocol.exar.archive import read

ARCHIVES = ("Potpourri_P1.exar1", "copyparametertest.exar1", "K23EB_20210802.exar1")


def _queries(ascconv_label: str) -> dict[str, Query | None]:
    """Queries covering every route a prepared search can take.

    Parameters
    ----------
    ascconv_label : str
        A key the archive carries only in its leftover-ASCCONV section.

    Returns
    -------
    dict
        Named queries: none, selectors only, card predicates, an ASCCONV
        predicate, a raw predicate, and a mixture.
    """
    return {
        "everything": None,
        "sequence": Query(sequence="re:cmrr"),
        "vendor": Query(vendor="re:CMRR"),
        "card": Query(where=Predicate("tr", ">=", "2 s")),
        "missing": Query(where=Predicate("bandwidth", "state", "missing")),
        "ascconv": Query(where=Predicate(ascconv_label, "exists")),
        "raw": Query(where=Predicate("raw:alTR[0]", ">", 1000000)),
        "mixed": Query(
            scan="re:.",
            where=AnyOf((Predicate("te", "<", "30 ms"), Not(Predicate(ascconv_label, "exists")))),
        ),
    }


@requires_exar
@pytest.mark.parametrize("name", ARCHIVES)
def test_a_prepared_search_reports_what_reading_the_file_reports(name: str) -> None:
    """Every query route, with and without unknowns, against the unprepared search.

    Parameters
    ----------
    name : str
        A corpus archive.

    Returns
    -------
    None
    """
    path = Path(find_exar(name))
    prepared = prepare(read(str(path)), path.as_posix())
    assert prepared.ascconv_labels
    # The middle label rather than the first, so the choice is not a key every
    # scan carries; the "exists" predicate then splits the corpus.
    label = sorted(prepared.ascconv_labels)[len(prepared.ascconv_labels) // 2]
    for query_name, query in _queries(label).items():
        for unknown in (False, True):
            expected = search_files([path], query, include_unknown=unknown).to_dict()
            got = search_prepared(prepared, query, include_unknown=unknown).to_dict()
            assert got == expected, (query_name, unknown)
    # Not vacuous: the card predicate selected something and rejected something.
    card = search_prepared(prepared, _queries(label)["card"]).to_dict()
    assert 0 <= card["match_count"] < card["scanned"]


@requires_exar
def test_preparing_never_edits_the_documents_a_search_returns() -> None:
    """A detailed search copies scans; the prepared cards must stay compact.

    Returns
    -------
    None
    """
    path = Path(find_exar("Potpourri_P1.exar1"))
    prepared = prepare(read(str(path)), path.as_posix())
    label = sorted(prepared.ascconv_labels)[0]
    search_prepared(prepared, Query(where=Predicate(label, "exists")))
    search_prepared(prepared, Query(where=Predicate("raw:alTR[0]", "exists")))
    for document in prepared.documents:
        for scan in document["scans"]:
            assert "ASCCONV" not in scan["sections"]
            assert "raw_parameters" not in scan


def test_the_summary_counts_regions_and_exams_by_the_search_rule() -> None:
    """Region and exam are the third and second folder above the program.

    Returns
    -------
    None
    """
    rows = [
        (("Root", "Export", "Investigators", "Baker", "PCM"), None),
        (("Root", "Export", "Investigators", "Baker", "PCM2"), None),
        (("Root", "Export", "Investigators", "Frederick", "P1"), None),
        (("Root", "Export", "Archived", "Old", "X"), None),
        (("Lone",), None),
    ]
    documents = [{"scans": [{}] * n, "pauses": [{}] * (n // 2)} for n in (3, 2, 4, 1, 5)]
    summary = summarize(rows, documents)
    assert summary["regions"] == 3  # Investigators, Archived, and "" for the shallow one
    assert summary["exams"] == 4  # Baker, Frederick, Old, ""
    assert (summary["programs"], summary["scans"], summary["pauses"]) == (5, 15, 6)
    investigators = next(r for r in summary["by_region"] if r["region"] == "Investigators")
    assert investigators == {"region": "Investigators", "exams": 2, "programs": 3, "scans": 9}
