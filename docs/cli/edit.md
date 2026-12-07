# Editing and assembling XA60 archives

## Patch displayed parameters

`patch` applies verified PDF-to-ASCCONV mappings to query-selected scans. Printed
labels and canonical glossary names work, including names with underscores. Values
use the displayed units; compatible unit strings are converted before writing.
The characterized ASCCONV representation is updated, along with Preview where
the mapping requires it. Unmapped variables and raw ASCCONV keys cannot be
modified through the supported writer.

```sh
# Review a change first; no archive is written without --out.
spt patch backup.exar1 --sequence cmrr_mbep2d_bold \
  --where 'tr = 650 ms' --set 'tr=2 s' --manifest review.json

# Write a new archive after applying the same selectors and changes.
spt patch backup.exar1 --protocol Rest --scan 're:^Minn_CMRR' \
  --set 'tr=2000' --set 'Suppress 16-bit DICOM=Off' --out edited.exar1
```

The hierarchy, sequence, vendor, family, `--where`, `--any`, and `--query` selectors
have the same meaning as in `query`. With no selector, `patch` selects every scan
in the archive. An empty or undecidable selection refuses the edit. Every requested
parameter must be writable for every selected scan: one failure aborts the whole
batch, with no partially patched output.

## Assemble protocols from a plan

`assemble` executes an ordered JSON plan. It can copy whole protocols, assemble
new protocols from donor scans, insert/move/delete steps, create and rename plain
instruction pauses, rename scans or protocols, update/remove copy links, and apply
query-selected mapped edits. The base archive's existing protocols are retained;
use `extract` afterwards if the deliverable should contain only selected protocols.

```sh
spt assemble base.exar1 plan.json --json                 # review only
spt assemble base.exar1 plan.json --out assembled.exar1 --manifest changes.json
```

For example, this plan creates a protocol with an ordered scout and resting-state
scan, adds an instruction, patches the new scan, and links its slices to the scout:

```json
{
  "sources": {"donor": "Potpourri_P1.exar1"},
  "operations": [
    {
      "op": "assemble",
      "source": "donor",
      "protocol": "Potpourri_P1",
      "parent": ["Research", "New study"],
      "name": "New rest protocol",
      "external_links": "drop",
      "donors": [
        {"source": "donor", "program": "Potpourri_P1",
         "scans": ["Localizer", "Minn_CMRR_2.3mm_S8_rest_6min"]}
      ]
    },
    {"op": "pause", "program": "New rest protocol", "name": "Check positioning", "position": 1},
    {"op": "patch", "query": {"protocol": "New rest protocol", "scan": "Minn_CMRR_2.3mm_S8_rest_6min"},
     "changes": {"tr": "2 s"}},
    {"op": "link", "program": "New rest protocol", "source": "Localizer",
     "target": "Minn_CMRR_2.3mm_S8_rest_6min", "group": "Slices"}
  ]
}
```

Donor paths resolve relative to the plan. `base` selects the original archive;
`session` selects the current working copy, including earlier plan operations.
Program and step addresses accept the same unambiguous paths and occurrence
selectors as the existing archive commands. Stable element ids reported in the
manifest also work. Positions are **zero-based and count pauses**, including
insertion before position zero and append at the current length. A move's position
is its index in the resulting order.

| Operation | Fields besides `op` |
| --- | --- |
| `copy_protocol` | `source` (default `base`), `protocol` (needed for multi-program donors), `parent`, `name` |
| `assemble` | Same template fields, plus ordered `donors`, optional `external_links` |
| `insert` | `program`, ordered `donors`, optional `position` (default append), `external_links` |
| `move` | `program`, `step`, `position` |
| `delete` | `program`, `steps` list, optional `external_links` |
| `pause` | `program`, instruction `name`, `position`; creates a plain pause without injector actions |
| `rename` | `program`, optional `step` (omitted renames the program), `name` |
| `patch` | Shared `query` object, `changes` object of displayed/canonical names to values |
| `link` | `program`, `source` and `target` step addresses, `group` (default `Slices`), optional boolean `copy_phase_encoding`, `copy_steps`, `ignore_last_step`, `ignore_measurements` |
| `unlink` | `program`, `source`, `target`, optional `group` (omitted removes every group for that pair) |

Each donor group specifies `source`, optional `program`, and an ordered `scans`
list. Alternatively, it can specify `source` and a shared `query` object, taking
matching acquisitions in donor running order. The scan-list form also copies
pauses. Internal links between selected donors are preserved with remapped
identities. Links crossing the selection boundary are rejected by default;
`"external_links": "drop"` explicitly permits their omission and records each in
the manifest. The same rule applies to deleting steps. Reordering refuses backwards
copy dependencies. `link` replaces an existing relation for the same pair/group;
other groups and unrelated relations are retained.

Whole-program copies preserve conditional execution metadata, links, pauses,
add-ins, and opaque scan content. Linear assembly and running-order changes refuse
programs with conditions, groups, selections, or branching edges. Empty resulting
protocols are refused. Unknown plan fields are errors rather than ignored typos.

## Use the Python API

The Python API uses the same operations and can edit fresh copies without a
write/read cycle:

```python
from siemens_protocol.analysis.edit import EditSession
from siemens_protocol.analysis.query import Query

session = EditSession("backup.exar1")
session.patch(Query(protocol="Rest", scan="bold"), {"tr": "2 s"})
session.apply_plan({"operations": [
    {"op": "pause", "program": "Rest", "name": "Wait for operator", "position": 0}
]})
review = session.manifest()
session.write("edited.exar1")
```

Each API call is transactional, and an entire plan rolls back if any operation
fails. An independent child changeset preserves the original head and instance
versions. A shared step is copied before a program-scoped parameter edit or rename,
so unselected programs keep their original values; deleting a shared step retains
the other programs' dependencies. The manifest includes selected identities,
parameter values before and after editing, running orders, full relation payloads,
intentionally dropped links, and every ASCCONV assignment actually changed by a
parameter edit.
New archives are serialized to a temporary file, read back, and structurally and
semantically validated within the characterized XA60 coverage before atomic
publication. Sources and donors cannot be overwritten,
including through symbolic/hard links. Existing unrelated outputs require
`--force` (API `force=True`). Both commands are available under the GUI's Edit tab.

For an already loaded base `Archive`, pass `source_path="backup.exar1"` to register
its file for overwrite protection. Donors supplied as archive objects are
in-memory inputs without file provenance; register donors by path for automatic
file protection. The manifest lists the paths the session protects.

## Supported edits

Editing currently supports XA60 archives and the characterized writable mappings.
ASCCONV is authoritative; Preview is a regenerable summary used to characterize
UI mappings. The supported writer changes only characterized representations of
UI controls. It refuses thickness/gap edits that would require recalculating
per-slice positions, including unsupported multi-group geometry. A refused scan
batch remains unchanged. Derived sequence variables, scan times, and unmapped
fields are preserved. Read FOV and phase-FOV percentage are both mapped UI
controls: the writer preserves their existing ratio when only read FOV changes,
and applies an explicitly requested percentage against the new read FOV.
