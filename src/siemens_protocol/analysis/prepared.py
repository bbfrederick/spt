"""An archive decoded once and kept for repeated searches.

A search over an ``.exar1`` reads the file, rebuilds every program's running
order and decodes each candidate scan, and on a whole-scanner export that is
tens of seconds a query -- nearly all of it independent of the query. A
:class:`PreparedArchive` does that work once.

Keeping every decoded scan whole is not affordable: about 97% of a decoded
scan is its ASCCONV block, held three ways -- the leftover-ASCCONV section,
the ``flat`` view built over it, and the raw table ``raw:`` predicates read --
which came to 3.4 GB for a 63 MB archive. So a prepared archive keeps each
scan's cards, Preview, header and provenance (~5 KB), plus the set of
ASCCONV labels any scan carries, and rebuilds the ASCCONV detail only for the
scans a query selects and only when a predicate can reach it. The protocol
text that detail comes from is already held by the :class:`Archive`.

Results are the same as :func:`~.query.search_files` gives, by construction:
``flatten_sections`` merges on exact key text and the cards precede the
ASCCONV section, so a cards-only ``flat`` agrees with the full one on every
card key, in the same order. The two differ only for a card key whose text is
also an ASCCONV key, and such a key canonicalizes to a name in the ASCCONV
label set, which sends any query touching it down the detailed path.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterator, Mapping, Sequence

from ..exar.archive import Archive, Program, Step
from ..exar.inspect import ASCCONV_SECTION, ascconv_table
from . import archive_view
from .flatten import flatten_sections
from .query import (
    All,
    AnyOf,
    Expression,
    Not,
    Predicate,
    Query,
    QueryReport,
    canonical_parameter_name,
    search,
    selected,
)
from .vocabulary import load_vocabulary


@dataclass(frozen=True)
class PreparedArchive:
    """One archive's programs decoded to their cards, ready to search.

    Attributes
    ----------
    source : str
        Path reported as each document's origin, as :func:`~.query.load_protocols`
        reports it.
    archive : Archive
        The archive, kept for the protocol text detail is rebuilt from.
    documents : tuple of dict
        One normalized document per program, in store order, each scan
        carrying its cards and a ``flat`` view over them but no ASCCONV
        section and no raw table.
    steps : tuple of tuple of Step
        Each program's protocol-running steps, aligned with its scans.
    ascconv_labels : frozenset of str
        Every key any scan's leftover-ASCCONV section carries.
    summary : dict
        Counts of regions, exams, programs, scans and pauses; see
        :func:`summarize`.
    """

    source: str
    archive: Archive
    documents: tuple[dict, ...]
    steps: tuple[tuple[Step, ...], ...]
    ascconv_labels: frozenset[str]
    summary: dict


def prepare(
    archive: Archive,
    source: str,
    rows: Sequence[tuple[Sequence[str], Program]] | None = None,
) -> PreparedArchive:
    """Decode every program of an archive to its cards.

    Parameters
    ----------
    archive : Archive
        The archive. It is read, never edited.
    source : str
        Path to report as each document's origin.
    rows : sequence of (path components, Program) or None, optional
        The archive's programs with their folder paths, when the caller has
        them already -- listing programs rebuilds every running order, which
        is about a second on a whole-scanner export. Computed when omitted.

    Returns
    -------
    PreparedArchive
        The decoded cards, the ASCCONV label set and the summary.
    """
    if rows is None:
        rows = [(archive.path_of(p.instance), p) for p in archive.programs]
    documents, steps, labels = [], [], set()
    for _path, program in rows:
        document = archive_view.as_protocol(archive, program, source, include_flat=False)
        for scan in document["scans"]:
            # A shallow copy is enough: the sections themselves are shared
            # with nothing, as_protocol having just built them.
            sections = dict(scan["sections"])
            labels.update(sections.pop(ASCCONV_SECTION, {}))
            scan["sections"] = sections
            scan["flat"] = flatten_sections(sections)
        documents.append(document)
        steps.append(tuple(s for s in program.steps if s.runs_a_protocol))
    return PreparedArchive(
        source=source,
        archive=archive,
        documents=tuple(documents),
        steps=tuple(steps),
        ascconv_labels=frozenset(labels),
        summary=summarize(rows, documents),
    )


def summarize(rows: Sequence[tuple[Sequence[str], Program]], documents: Sequence[dict]) -> dict:
    """Count what an archive holds, by the levels a query filters on.

    Region and exam follow the rule :func:`~.query.search` applies to a scan's
    path -- the third and second folder above the program -- so a count here
    agrees with what a ``region`` or ``exam`` selector reaches. A program
    nested shallower than that has no region (or exam) and is counted under
    an empty name rather than given a guessed one.

    Parameters
    ----------
    rows : sequence of (path components, Program)
        Each program with its folder path, the program's own name last.
    documents : sequence of dict
        The programs' documents, aligned with ``rows``.

    Returns
    -------
    dict
        ``regions``, ``exams``, ``programs``, ``scans`` and ``pauses`` totals,
        and ``by_region``: one entry per region with its own counts.
    """
    by_region: dict[str, dict[str, Any]] = {}
    for (path, _program), document in zip(rows, documents):
        region = path[-3] if len(path) >= 3 else ""
        exam = path[-2] if len(path) >= 2 else ""
        entry = by_region.setdefault(
            region, {"region": region, "exams": set(), "programs": 0, "scans": 0}
        )
        entry["exams"].add(exam)
        entry["programs"] += 1
        entry["scans"] += len(document["scans"])
    regions = [
        {**entry, "exams": len(entry["exams"])} for entry in sorted(by_region.values(), key=_named)
    ]
    return {
        "regions": len(regions),
        "exams": sum(entry["exams"] for entry in regions),
        "programs": len(documents),
        "scans": sum(len(d["scans"]) for d in documents),
        "pauses": sum(len(d.get("pauses", [])) for d in documents),
        "by_region": regions,
    }


def _named(entry: Mapping[str, Any]) -> str:
    """Sort key for a region entry: its name, case folded.

    Parameters
    ----------
    entry : Mapping
        A ``by_region`` entry.

    Returns
    -------
    str
        The region name, case folded.
    """
    return str(entry["region"]).casefold()


def search_prepared(
    prepared: PreparedArchive,
    query: Query | None = None,
    *,
    include_unknown: bool = False,
    vocabulary_dir: str | None = None,
) -> QueryReport:
    """Search a prepared archive, decoding detail only where a query needs it.

    Parameters
    ----------
    prepared : PreparedArchive
        From :func:`prepare`.
    query : Query or None, optional
        Selectors and predicates; omitted selects every scan.
    include_unknown : bool, optional
        Include undecidable candidates with ``matched=None``.
    vocabulary_dir : str or None, optional
        Directory containing release vocabulary overlays.

    Returns
    -------
    QueryReport
        The report :func:`~.query.search_files` gives for the same file.
    """
    query = query or Query()
    ascconv, raw = _detail_needed(prepared, query, vocabulary_dir)
    documents = _detailed(prepared, query, ascconv, raw) if ascconv or raw else prepared.documents
    return search(documents, query, include_unknown=include_unknown, vocabulary_dir=vocabulary_dir)


def _detail_needed(
    prepared: PreparedArchive, query: Query, vocabulary_dir: str | None
) -> tuple[bool, bool]:
    """Whether a query can reach the ASCCONV section, and the raw table.

    Parameters
    ----------
    prepared : PreparedArchive
        The archive searched.
    query : Query
        The query, whose aliases take part in naming as they do in a search.
    vocabulary_dir : str or None
        Release vocabulary overlays.

    Returns
    -------
    tuple of bool
        ``(ascconv, raw)``: a predicate names a parameter some ASCCONV key
        canonicalizes to, and a predicate reads the raw table.
    """
    asked = list(_parameters(query.where))
    raw = any(name.startswith("raw:") for name in asked)
    plain = [name for name in asked if not name.startswith("raw:")]
    if not plain:
        return False, raw
    versions = {d.get("software_version") or "" for d in prepared.documents}
    for version in versions:
        vocabulary = load_vocabulary(version, vocabulary_dir)
        reachable = {
            canonical_parameter_name(label, vocabulary, query.aliases)
            for label in prepared.ascconv_labels
        }
        if any(
            canonical_parameter_name(name, vocabulary, query.aliases) in reachable
            for name in plain
        ):
            return True, raw
    return False, raw


def _parameters(expression: Expression) -> Iterator[str]:
    """Every parameter name a ``where`` expression reads.

    Parameters
    ----------
    expression : Expression
        A predicate or Boolean combination.

    Yields
    ------
    str
        Each predicate's parameter, in expression order.
    """
    if isinstance(expression, Predicate):
        yield expression.parameter
    elif isinstance(expression, Not):
        yield from _parameters(expression.condition)
    elif isinstance(expression, (All, AnyOf)):
        for condition in expression.conditions:
            yield from _parameters(condition)


def _detailed(prepared: PreparedArchive, query: Query, ascconv: bool, raw: bool) -> Iterator[dict]:
    """The prepared documents, with detail rebuilt for the scans a query selects.

    Parameters
    ----------
    prepared : PreparedArchive
        The archive searched; its documents are copied, never edited.
    query : Query
        Decides which scans are selected, by :func:`~.query.selected`.
    ascconv : bool
        Restore each selected scan's leftover-ASCCONV section and its ``flat``.
    raw : bool
        Attach each selected scan's raw ASCCONV table.

    Yields
    ------
    dict
        One document per program, in store order.
    """
    for document, steps in zip(prepared.documents, prepared.steps):
        scans = list(document["scans"])
        for position, (scan, step) in enumerate(zip(scans, steps)):
            if selected(query, document, scan, position) is not None:
                scans[position] = _with_detail(scan, step, ascconv, raw)
        yield {**document, "scans": scans}


def _with_detail(scan: dict, step: Step, ascconv: bool, raw: bool) -> dict:
    """A copy of a prepared scan carrying the detail a query needs.

    Parameters
    ----------
    scan : dict
        The prepared scan.
    step : Step
        The step it was decoded from.
    ascconv : bool
        Restore the leftover-ASCCONV section, last as ``as_protocol`` puts it,
        and rebuild ``flat`` over all sections.
    raw : bool
        Attach the raw ASCCONV table as ``raw_parameters``.

    Returns
    -------
    dict
        The detailed copy.
    """
    detailed = dict(scan)
    if ascconv:
        sections = dict(scan["sections"])
        sections[ASCCONV_SECTION] = archive_view.unlabelled_ascconv(
            step.protocol, sections.get("Preview", {})
        )
        detailed["sections"] = sections
        detailed["flat"] = flatten_sections(sections)
    if raw:
        detailed["raw_parameters"] = ascconv_table(step.protocol.xprotocol)
    return detailed
