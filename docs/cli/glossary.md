# Parameter glossary

Look up a sequence's known variables from the information packaged with `spt`.
No protocol file is required:

```sh
spt glossary --sequence cmrr_mbep2d_bold
spt glossary --sequence cmrr_mbep2d_bold --release VE11C --json
spt glossary --scan 'rfMRI REST ME PA XA60'
spt glossary                       # list known XA60 sequences
```

The catalog includes parameter names and printed sections learned from the PDF
corpus, joined to the characterized write mappings. XA60 is the default release;
`--release` selects another. A known scan name can act as an alias for its sequence.
`mapped_conditional` identifies a characterized mapping and lists its stored key,
encoding, sequence/build/mode conditions and evidence. Unmapped variables remain
searchable and are not offered for editing. The catalog lists known controls;
it is not an exhaustive specification for every possible sequence build.

## Look up controls in a file

An input file or directory is optional. Supply one to inspect the variables,
values and mapping applicability of particular scans:

```sh
spt glossary backup.exar1 --sequence cmrr_mbep2d_bold
spt glossary protocol.pdf --scan 'rfMRI REST ME PA XA60'
spt glossary examples/XA60 --vendor re:CMRR --family re:EPI --json --out glossary.json
spt glossary backup.exar1 --scan 're:REST' --raw
```

File-backed lookups also use the query command's hierarchy selectors. They
list parameters observed in the selected files, grouped by release and
sequence; it does not claim to enumerate controls absent from those files.
Each entry includes recorded labels, a canonical `query_name`, sections,
observed values and states, occurrence counts, and source scan examples.
`--raw` adds exact ASCCONV keys, including array indices, for searches.
Archive Preview entries with blank displayed labels are internal metadata and
are excluded from the glossary's displayed-variable list.

## Interpret edit mapping evidence

User editing requires a verified mapping between a displayed PDF parameter and
ASCCONV. A searchable name alone does not establish modification support:

* `mapped`: the mapping resolver accepts the displayed label for this concrete
  archive scan, applying its sequence, build and acquisition-mode gates. The
  glossary records its write name, raw key, choices, scale, offset, reference
  field, packed bit, supported builds and mapping evidence. New parameter
  values still undergo the writer's release, conversion, geometry and validation
  checks. The installed sequence performs its own checks on the scanner.
* `unsupported`: the writer refuses the displayed label. The reason explains
  whether it is unmapped, derived, ambiguous or outside the verified build.
* `unverified`: a PDF or parsed JSON supplies the displayed name, but an
  original archive is required to check the concrete scan's writer support.
* `raw_only`: an exact stored key is searchable, but is not offered for user
  editing without a verified displayed-parameter mapping.

The JSON output marks these cases with `modifiable`, counts supported scan
occurrences separately, and sets `characterization_needed` for missing or
out-of-scope mappings. Derived read-only parameters are excluded from that
mapping backlog. Characterization requires establishing the displayed label's
stored assignment, encoding and sequence/build scope; the glossary never
infers a write mapping from a similar-looking raw key.

`modifiable` describes mapping availability, not permission for every requested
value. It currently does not fully account for release restrictions, conversion
state, or geometry edits requiring calculated positions. Older-release catalog
lookups can also inherit XA60 mapping annotations. The supported writer's review
is the final check for a proposed edit; non-XA60 writing remains unsupported.

## Use the Python API

Python callers use `sequence_glossary(Query(sequence=...))` for package knowledge,
or `glossary_files(inputs, Query(scan=...))` to inspect files, from
`siemens_protocol.analysis.glossary`. Both return `GlossaryReport` with `to_dict()`.
File lookups accept `include_raw=True`; both accept release and vocabulary options.
The GUI exposes both under Query → Parameter glossary; leave its input empty
for a catalog lookup. Exact raw indices and hierarchy selectors require files.
Input errors and exit codes follow `query`.

The packaged parameter index is reproducible from the PDF golden snapshots:
`.venv/bin/python -m siemens_protocol.analysis.glossary_catalog tests/golden --out
src/siemens_protocol/analysis/glossary_catalog.json`. It stores names and coverage
evidence, not parameter values or scanner defaults.
