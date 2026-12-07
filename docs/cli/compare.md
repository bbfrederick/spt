# Compare protocols and archives

## Comparing two archives

An `.exar1` stores no cards — what a page splits into Routine, Contrast and
Geometry is a property of the page — so a scan read from an archive used to
carry only the console's `Preview` summary, about forty parameters. Comparing
two archives therefore compared **3.8%** of each protocol and said nothing
about the rest: on one real pair, 82 ASCCONV assignments differed and the
report showed 8, with five scans called *identical* because every difference
they had sat outside `Preview`.

A scan read from an archive now carries three things:

- **`Preview`** — a compact displayed view retaining console rendering when it
  agrees with the characterized ASCCONV reading. Stale mapped values are replaced
  in this analysis view; the source archive remains unchanged.
- **The cards.** Every parameter the mapping table can decode, under its
  printed label, on each card the corpus records it printed on:
  `sAdjData.uiAdjWithBC = 0x1` reads as `Adjust with Body Coil: On` under
  `System - Adjustments`, and a CMRR flags word becomes fourteen named
  checkboxes under `Sequence - Special`. This is the view someone changing a
  protocol on the console works from.
- **`ASCCONV`** — remaining assignments not already represented by mapped
  readings, by exact key. The mapping table covers only part of the displayed
  controls, so raw assignments expose differences that cannot yet be explained
  using UI labels. This completes coverage of the ASCCONV assignments, including
  those five previously silent scans; it does not cover the entire XProtocol tree.

```
    Resolution - Filter
      ~ Distortion Correction: Off  |  2D
    System - Adjustments
      ~ Confirm Frequency: Always  |  Never
      + Adjust with Body Coil: On
    Sequence - Special
      ~ MB RF phase scramble: Off  |  On
      ~ Suppress 16-bit DICOM: Off  |  On
```

A quantity printed on several cards is emitted under each, because the console
really does offer it on each and keeps them in sync. The flattened view folds
those back into one reading whose `sections` name where it was found, so the
comparison reports it once rather than four times. Preview rendering is retained
when it agrees with ASCCONV, including characterized phase-FOV display rounding;
ASCCONV remains authoritative when they disagree. Use `roundtrip` to inspect
Preview regeneration separately from substantive stored changes.

The decode is checked against the console rather than trusted:
`test_a_decoded_parameter_matches_the_card_that_printed_it` sweeps every
archive with a printout beside it — some nine thousand readings — and requires
each decoded value to match what the console displayed from those same bytes.

**Save stamps are reported as cosmetic.** `tCheckUUID`, the GUID leading
`sWipMemBlock.tFree` and `sSpecPara.lFinalMatrixSize*` — which hold a date and
a time despite their names — are rewritten on every save, so two archives
differing only there are the same protocol stored twice. They are counted and
shown with `--show-cosmetic`, not as substantive differences.

## Comparing protocols

`diff` answers the question a rebuild actually poses: what really changed, as
opposed to what Siemens merely renamed. It has two modes.

**Protocol against protocol.** Scans are aligned by *sequence*, not by name — a
protocol can print the same name twice (two field maps), and a release can
rename one scan while leaving its position alone. An inserted or deleted scan is
reported as such instead of shifting everything after it out of step.

Whole-protocol comparisons also compare copy-reference links (including their
options) and pause instructions when both inputs carry that metadata. Link
storage order is ignored; pause order and placement matter. Endpoints follow
aligned scans, so inserting an earlier scan does not itself change a link.
Changed options and moved pauses appear as removal of the old entry and
addition of the new one. These changes set a nonzero exit status and are
reported separately as `execution_count` and `execution_differences` in JSON.
They remain visible under a parameter-section filter, like unmatched scans.
PDF exports do not record links or pauses: the report warns when those cannot
be compared, rather than treating missing metadata as an empty execution plan.
Legacy protocol JSON that omitted copy-link options is compared by endpoints
and group, with a warning that options were not compared; use the original
archives to include those options.

**Scan against scan.** Name a scan per side with `--left-scan` and `--right-scan`.
With two files that compares one scan of each; with one file it compares two scans
of that file. The names need not match, which is the point — a scan the site or the
vendor renamed still has a counterpart. Naming only one side uses the same name on
the other.

A scan is named by **as much of its path as it takes to name one, and no more**:

```sh
spt diff backup.exar1 --left-scan "CMRR spectro scans/eja_svs_slaser" \
                                        --right-scan "CMRR test scans/eja_svs_slaser"
```

A bare name where it is unique, the protocol prepended where it is not, more of the
path above that where two protocols share a name. A zero-based index still works and
is still an index within the protocol, so `--scan 0` is unchanged and `Mair test/3`
is its qualified form. Components must be the **unbroken** tail of the path: skipping
a level would let two addresses that look equally specific behave differently, so
`Frederick/eja_svs_slaser` is refused — with the full paths it nearly matched, so the
missing component can be read off:

```
no scan at Frederick/eja_svs_slaser. Components must be the trailing part of the
path, unbroken. These end in 'eja_svs_slaser':
  Root/Export/Investigators/Frederick/CMRR test scans/eja_svs_slaser
  Root/Export/Investigators/Frederick/CMRR spectro scans/eja_svs_slaser
```

Because a scan address can name the protocol holding it, a scan of a multi-protocol
archive usually needs no `--program` at all.

**A name a protocol uses twice** takes an occurrence, counting from one in acquisition
order: `SpinEchoFieldMap_AP#2`. No amount of path separates those, and they are not
rare — `R01StressDyn` prints three names twice each, and 11 of one backup's 31
protocols repeat a name, one of them fifteen times. A bare repeated name is **refused**
rather than resolved to the first, which is a change: it used to pick the first
silently.

**Protocol against protocol, out of an archive.** An `.exar1` export holds one
protocol, but a scanner *backup* holds every protocol on the machine, so each
side needs to say which it wants: `--left-program` and `--right-program`. Naming
a different protocol on each side of a single archive compares two of that
backup's protocols, without exporting either one first:

```sh
# one protocol of a backup against its own single-protocol export
spt diff backup.exar1 Potpourri_P1.exar1 --left-program Potpourri_P1

# two protocols of one backup
spt diff backup.exar1 --left-program MEMPRAGE --right-program MEMPRAGE_test
```

A protocol is named the same way a scan is: as much of its path as it takes.
A bare name usually, and more where two protocols share one — `NAV_optionscan_
P1_loadtest` holds two both named `NAV_optionscan_P1 (2)`, under `Investigators`
and `Investigators (2)`, so only the directory above separates them and the
refusal lists paths rather than names. Naming no protocol at all is refused
rather than resolved to whichever comes first. The same two flags
are on `vocab suggest` and `vocab check --against`, which take two exports for
the same reason.

Because scans are aligned by sequence rather than by name, a matched pair can still
be spelled differently on each side. Whenever that happens the report says so
explicitly, rather than leaving you to infer it:

```
Names do not match exactly - rfMRI_REST_ME_PA_distortion (left) corresponds to rfMRI_REST1_ME_PA_distortion (right)
```

In a whole-protocol comparison the note leads the affected scan's block; when you
named the two scans yourself it leads the report.

Naming the same file on both sides is the same request as giving it once, and costs
one parse rather than two — unless the two sides want different protocols out of it,
which is a real request rather than a repetition:

```
spt diff p.pdf        --left-scan AP --right-scan PA   # identical
spt diff p.pdf p.pdf  --left-scan AP --right-scan PA   # to this
```

Comparing the two field maps
of one protocol is a good check that they differ only where they should:

```
$ spt diff R01StressDyn.pdf --left-scan SpinEchoFieldMap_AP#1 --right-scan SpinEchoFieldMap_PA#1
SpinEchoFieldMap_AP -> SpinEchoFieldMap_PA
  parameters
    Sequence - Special
      ~ Invert RO/PE polarity: Off  |  On
```

### Where a difference lives

A difference is only useful if you can find the control that produces it, so
each one is listed under the section that prints it — and specifically the
section in the **right-hand** protocol, since that is the one being edited.
Sections come out in the order the right-hand file prints them, and within a
section the parameters keep their printed order too, so reading the report
top to bottom is the same walk you make through the scanner's own tabs.

A parameter the right-hand release no longer prints has no section there, so it
is filed under the one it had on the left. A section only the left-hand file
has is slotted in beside its own card rather than dumped at the end: VB17A's
single `Contrast` lands next to VE11C's `Contrast - Common`, not pages away
from it.

`--filter` narrows the report to one card. Names are the top-level section,
lower-cased — `properties`, `routine`, `contrast`, `resolution`, `geometry`,
`system`, `sequence`, and so on — so one name covers all of that card's tabs:
`contrast` brings both `Contrast - Common` and `Contrast - Dynamic`. A full
section name is accepted and folded to its card, so a name pasted out of the
report works. `header` selects the scan's header box, which is not a card but
can be asked for the same way. Give several by repeating the option or with a
comma-separated list, and a name no section matches is an error that lists the
ones these two files do have.

```
$ spt diff VE11C/R01_Mindfulness.pdf XA60/R01_Mindfulness.pdf --scan AAHScout_64ch --filter geometry
--- VE11C/R01_Mindfulness.pdf: AAHScout_64ch
+++ XA60/R01_Mindfulness.pdf: AAHScout_64ch
showing only sections: geometry

AAHScout_64ch
  parameters
    Geometry - Tim Planning Suite
      + Set-n-Go Protocol: Off
      ~ Table position -> Table Position: [H, 0 mm]  |  [0 mm, H]
      + Inline Composing: Off
  cosmetic: 1 relabeled (use --show-cosmetic to list)
```

Filtering happens *after* the two sides are paired, never before. Siemens moves
parameters between cards across releases, and restricting each side's keys
first would leave a moved parameter matched against nothing — reported as an
addition that never happened. Because the filter only ever hides a difference
that was already classified, running every section in turn reproduces the
unfiltered report exactly, each difference once. The counts it prints describe
the filtered view, which is why the report says which sections it was
restricted to.

| Option | Meaning |
| --- | --- |
| `--left-scan ADDR` | Scan to take from the left input: a name, a zero-based index, or as much of its path as names one. `#2` picks one of a repeated name. |
| `--right-scan ADDR` | Scan to take from the right input. Omit either to reuse the other's name. |
| `--scan NAME` | Shorthand: once for both sides, twice for left then right. |
| `--left-program ADDR` | Which protocol to take from the left `.exar1` — as much of its path as names one. Needed only when it holds more than one and no scan address says which. |
| `--right-program ADDR` | The same for the right. Name a different one on each side of a single archive to compare two of its protocols. |
| `--filter SECTION` | Report only this top-level section. Repeatable, or comma-separated. |
| `--exact-keys` | Compare key spellings literally; do not match relabeled keys. |
| `--show-cosmetic` | List relabeled, recased and reformatted differences instead of counting them. |
| `--show-identical` | Include scans that have no differences. |
| `--json` | Emit the comparison as JSON. |
| `--out PATH` | Write the report to a file instead of stdout. |

Either input may be a PDF, an `.exar1` archive, or JSON this tool wrote earlier,
so a protocol can be parsed once and compared many times. Note what an archive
carries on this path: compact displayed and mapped parameters when comparing
with a PDF, plus the remaining ASCCONV assignments when both inputs are archives.
A PDF cannot supply the internal assignments or copy-reference graph needed for
a full archive comparison. Use `roundtrip` for scanner-return preservation checks
including links, ordered pauses, and add-ins. The exit status is `1` when the two
sides differ and `0` when they match, which makes it usable in a check. Two
things count as differing: a substantive parameter difference, and a scan
present on one side only — two protocols of different lengths are not the same
protocol, and the unmatched scan has no counterpart whose parameters could
register the difference. A scan matched under a different name does *not* count;
the report names both spellings, and counting it would fail every check on a
protocol whose scans were renamed between releases. `--json` carries
`substantive_count` and `unmatched_count` separately, so a script can tell which
it got.

### Standard parameter names

Case-folding and abbreviations only reach relabeling that is typographic.
Between releases Siemens also *reorganizes*: VE11C's `PAT mode` is XA60's
`Acceleration Mode`, its `Img. Scale Cor.` is `Image Scaling`, and its `Load
images to viewer` names a viewer that was itself renamed to MR View&GO. Nothing
in the spelling connects those.

So each release carries a JSON dictionary in
`src/siemens_protocol/analysis/vocabulary/` mapping its own labels onto shared
**canonical names**, which use lowercase words joined with underscores.
Ordinary normalization uses the same format: `Dist. factor` becomes
`distance_factor`, and `Suppress DICOM file output` becomes
`suppress_dicom_file_output`. Vocabulary keys retain the original PDF labels:

```json
{ "aliases": { "PAT mode": "acceleration_mode" } }     // VE11C.json
{ "aliases": { "Acceleration Mode": "acceleration_mode" } }   // XA60.json
```

The mapping works in both directions — `vocab list --canonical NAME` answers
what each release calls a standard parameter:

```sh
spt vocab list --canonical acceleration_mode
spt vocab list VE11C          # every mapping, with its notes
spt vocab check               # validate the dictionaries
```

A lookup that misses on the literal label is retried on its normalized form, so
one entry covers a release's own spelling variants — XA60 prints both
`Acceleration Mode` and `Accel. Mode`, and a single mapping catches each.
Query parameters accept spaces or underscores between words; the glossary's
bracketed query names use underscores. Canonical names emitted by the API now
use underscores for ordinary labels as well as vocabulary aliases.

Point `--vocabulary DIR` at a directory of JSON files to overlay the shipped
ones without editing the installed package; `--no-vocabulary` on `diff` turns
the layer off entirely.

#### How the vocabulary is curated

A wrong entry is worse than a missing one: it hides a real difference instead of
merely failing to explain one. Statistical pairing cannot be trusted here — any
two parameters that exist in only one release and sit in the same section
co-occur perfectly, which is how a naive pass confidently proposes
`Save uncombined` → `Radial Sorting`.

`vocab suggest LEFT RIGHT` therefore proposes candidates *with their evidence*
(support, value agreement, section agreement, and the actual values on each
side) and never applies them. Two rules held while curating the shipped data:

- **Only one-to-one renames qualify.** XA60 *merged* VE11C's `Normalize` and
  `Prescan Normalize` into one parameter, and *split* `Reference scan mode` into
  two. Neither is a rename, so neither is mapped; both stay visible as an add
  plus a remove. Declined candidates are recorded in each file's `rejected`
  block with the reason, so nobody re-adds them later.
- **Mappings are verified against real exports.** `vocab check --against A.pdf
  B.pdf` catches a mapping that *steals* a match — one where the other release
  still prints the source label natively. That is exactly what a split parameter
  looks like, and it is invisible to a check of the dictionaries alone.

### Cosmetic versus substantive

Markers in the report: `~` changed, `-` only on the left, `+` only on the right,
`R` relabeled, `c` recased, `f` reformatted. The first three are substantive and
are listed in full; the last three are cosmetic and are summarized unless you
pass `--show-cosmetic`.

Keys are matched after folding case, punctuation and a **short table of
confirmed abbreviations** (`Dist.`→`Distance`, `Accel.`→`Acceleration`,
`comp.`→`Compensation`, `Corr.`→`Correction`, `enc.`→`encoding`,
`Ref.`→`Reference`, `suppr.`→`Suppression`). Values are compared likewise:
`Single shot` versus `Single Shot` is recased, `1` versus `1.00` is reformatted.

Only a bare token is expanded, never a prefix, which is what keeps `comp.` from
touching `Inline Composing` or `Compensate T2 Decay`. Expanding an abbreviation
also covers a label's numbered variants for free — `Flow comp. 1` pairs with
`Flow Compensation 1` — where a vocabulary entry would need one line per
spelling. That is the test for which mechanism a difference belongs in: a pure
abbreviation goes in the table, a genuine rename goes in a vocabulary.

Two rules keep this honest, and both matter more than they look:

- **Nothing is silently merged.** A relabeled key is reported with *both*
  spellings, and if its value also changed it stays substantive. `Distortion
  Corr.: Off` versus `Distortion Correction: 3D` is a real change that happens
  to be wearing a new name.
- **Only provable equivalences are folded.** The table is deliberately short
  rather than a similarity threshold. `Fat sat. mode` and `Fast Mode` are one
  letter apart and are entirely different parameters; a fuzzy matcher would pair
  them and invent a value change. Semantic renames like `Coil Select Mode` →
  `Coil Selection` are left as an add plus a remove for you to judge, because
  the tool cannot know they are the same thing.

Use `--exact-keys` to switch normalization off entirely and see the raw picture.
On the matched VE11C/XA60 examples that roughly doubles the reported count, which
is a fair measure of how much of a cross-version diff is pure relabeling.

A parameter that repeats within a scan (`Slice Group`, `Slice Group #2`) is
compared as a *group* rather than position by position, because the two releases
do not always print such a group in the same order and pairing `#2` against `#2`
would invent misleading matches.
