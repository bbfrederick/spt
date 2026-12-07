# Searching across protocol files

`query` searches every protocol in each archive, or scans in PDF exports and
parsed protocol JSON. Give multiple inputs, or a directory to search recursively:

```sh
spt query examples/XA60 --vendor 're:CMRR' --family 're:EPI' \
  --where 'Suppress 16-bit DICOM = Off'
spt query first.exar1 second.pdf --region Investigators --exam Frederick \
  --protocol 're:CMRR' --where 'TR >= 2 s' --json
```

## Select by hierarchy and sequence

Names match exactly, ignoring case. Prefix a selector with `re:` for a regular
expression. Selectors are `--region`, `--exam`, `--protocol` (`--program`),
`--scan`, `--path`, `--sequence`, `--family`, and `--vendor`. Region and exam
come from the trailing Region / Exam / Protocol / Scan path components; missing
levels remain empty. Results keep the source file, full escaped path, zero-based
scan index, software release, sequence identity, and queried parameter readings.
`--protocol` also accepts a trailing path such as `'Frederick/UIC tests'` to
distinguish protocols with the same name in different exams. Escape a slash
inside a name as `\/`. Archive hierarchy filters are applied before parameter
decoding, so a narrow search avoids decoding unrelated protocols; the total
scan count still includes scans rejected by the selectors.

## Filter by parameter

Repeat `--where` for AND; add `--any` for OR. Conditions support `=`, `==`, `!=`,
`>`, `>=`, `<`, `<=`, and `~` (regular-expression search on the value). Examples:

```sh
spt query backup.exar1 --where 'TR >= 2 s' --where 'TE < 40 ms'
spt query backup.exar1 --where 'TR is conflicting' --where 'TE is missing' --any
spt query backup.exar1 --where 'raw:alTE[1] > 30000'
```

Numeric comparisons convert time (`s`, `sec`, `ms`, `us`, `µs`, `min`), length
(`m`, `cm`, `mm`), and frequency (`Hz`, `kHz`) units. Other units must agree.
Include units for displayed numeric parameters: unitless `2` cannot be compared
to `2 s`. `raw:` reads an exact ASCCONV key from an archive, preserving array
indices and using its stored units. The complete raw table is available when
reading `.exar1`; a PDF contains only displayed parameters.

Parameter names use the existing release vocabularies and abbreviation rules.
Use canonical names such as `acceleration_mode` to search renamed parameters
across releases. Unverified synonyms are not inferred: this corpus calls the
CMRR control `Suppress 16-bit DICOM`. A query file can supply aliases you have
verified, mapping your shorthand to the recorded label.

Readings have four states: `known`, `missing` (not recorded in this input),
`unknown` (recorded without a usable value), and `conflicting`. A comparison
against missing/conflicting values, uninterpretable numbers or incompatible units
is undecidable. Negating it remains undecidable. `PARAM is STATE` and
`PARAM exists` test the recorded state explicitly. `--include-unknown` displays
undecidable candidates with `matched: null`; they are counted separately from
true matches. Every occurrence of a known repeated parameter must satisfy its
comparison. Missing does not establish that a setting is absent from the scanner.

## Write a JSON query

For nested Boolean expressions, use `--query query.json`:

```json
{
  "vendor": "re:CMRR",
  "family": "re:EPI",
  "where": {
    "all": [
      {"parameter": "Suppress 16-bit DICOM", "value": "Off"},
      {"any": [
        {"parameter": "TR", "op": ">=", "value": "2 s"},
        {"not": {"parameter": "TE", "op": "exists"}}
      ]}
    ]
  }
}
```

CLI selectors override the query file's selectors; extra `--where` conditions
are ANDed with its expression. `--vocabulary DIR` overlays parameter mappings.
`--json` emits results, counts, warnings and input errors; `--out FILE` saves
them. A completed search, including one with no matches, exits 0. Failed inputs
are retained in the report and cause exit 1; invalid query syntax causes exit 2.
Directory discovery reads PDFs and `.exar1` files. Name parsed JSON explicitly
to avoid reading unrelated reports or cached duplicates beside the originals.
Archive JSON emitted by `archive` requires the original `.exar1` as input.

## Use the Python API

Python callers use the same API:

```python
from siemens_protocol.analysis.query import All, Predicate, Query, search_files

query = Query(
    vendor="re:CMRR",
    family="re:EPI",
    where=All((
        Predicate("Suppress 16-bit DICOM", "=", "Off"),
        Predicate("TR", ">=", "2 s"),
    )),
)
report = search_files(["backup.exar1", "protocol.pdf"], query)
for match in report.matches:
    print(match["source_file"], match["path"], match["scan_index"])
```

`search(documents, query)` evaluates normalized protocol dictionaries directly;
`load_protocols(path)` reads all programs from one archive or a PDF/parsed JSON.
`Query.from_dict` accepts the JSON form. `All`, `AnyOf`, and `Not` combine
`Predicate` objects; `parameter_reading` exposes values and their state.
Queries read files without modifying them. The GUI's Query tab offers the same
selectors, conditions, query file and output options for a file or directory.
