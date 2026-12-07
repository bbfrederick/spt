# Inspect protocols and archives

## Listing a protocol

`list` inventories one protocol in acquisition order — index, scan name,
sequence binary and acquisition time — and totals the scan time:

```
$ spt list examples/XA60/ELS2_20210802XA60.pdf
examples/XA60/ELS2_20210802XA60.pdf (XA60)

   #  scan                                   sequence         TA
  --  -------------------------------------  --------  ---------
   0  localizer                              fl           19 sec
   1  AAHScout                               fl           17 sec
*  2  T1_MEMPRAGE_64ch                       tfl_me     6:02 min
*  3  slice_positioning 22 degree angle CCF  epfid        10 sec
*  4  rfMRI_REST_AP_CCF                      epfid     10:10 min
*  5  rfMRI_REST_PA_CCF_distortion           epfid        18 sec
*  6  SpinEchoFieldMap AP CCF                epse          8 sec
*  7  VOC_run1_AP_CCF                        epfid      4:10 min
*  8  VOC_run2_AP_CCF                        epfid      4:10 min
*  9  VOC_run3_AP_CCF                        epfid      4:10 min
* 10  VOC_run4_AP_CCF                        epfid      4:10 min
* 11  EmotionConflict_AP_CCF                 epfid     13:24 min
  12  t2_tse_dark-fluid_tra                  tir        4:14 min
  13  pd+t2_tse_tra                          tse        2:11 min
  14  resolve_4scan_trace_tra_p2_192         resolve    1:55 min
  --  -------------------------------------  --------  ---------
      total (15 scans)                                     55:48

10 of 15 scans do not run a recognized Siemens sequence (* third-party, ? not
accounted for). Run 'sequences' for what they are.
```

The leading mark is the one thing here that is not copied off the page: `*`
means the scan runs a sequence Siemens did not supply, `?` that the tool could
not account for it either way. Ten of these fifteen scans are third-party, and
that number rather than the 55:48 is what decides how much work a release
migration is — see [third-party sequences](sequences.md).

Times are shown exactly as the export prints them, which is not consistent:
VE11C writes `6:02` and `8.0 s`, the Numaris/X releases write `6:02 min` and
`9 sec`. All four are understood, and the total is normalized to `M:SS`, or
`H:MM:SS` past an hour.

A time the parser cannot read is marked `?` and left out of the total, with a
count printed underneath. It is never counted as zero — a total that quietly
omits a scan reads as though it covered everything.

`--json` emits the same data with each duration in seconds plus a
`total_seconds`, and each row's `verdict`, for scripting. The input may be a
PDF or a JSON file from `parse`, including one written with `--no-flatten`:
the mark is derived from scan headers and sections, never from the flattened
view.

### Scans needing conversion

A scan whose protocol was saved under an older software baseline, and not yet
converted, carries `sProtConsistencyInfo.tBaselineString = "ConversionNeeded"`,
and the console greys it out on import. `list` marks each such scan `%`, in a
column left of the `*`/`?` verdict mark; the column appears only when some
scan needs it, and `--json` gives those rows `"needs_conversion": true`.

```
$ spt list archive.exar1 --program "Investigators/XChen/Lactate MRS CSO"
 *  6  fastestmap                         fastestmap             0:30  (>1)
%*  7  jn_svs_special_ve11c_AP_new        jn_svs_special_ve11c   3:24
```

The flag is per scan, and one protocol commonly holds both kinds. Only an
archive can carry it -- a protocol needing conversion cannot be printed -- and
only one exported with the console's "Show inconsistent" option checked;
without it those scans are left out of the file, and nothing in the file says
so.

### Copy-parameter links

A scan can be linked on the console so it copies its slices, centre, table
position and so on from another scan. The printout does not record this, so
links appear only when the input is an `.exar1` archive. A *link set* is one
source scan and every scan copying from it; sets are numbered from 1 in the
running order of their sources. `list` adds a `links` column marking the
source of set X as `(X>)` and each scan copying from it as `(>X)`; a scan
belongs to at most one set:

```
$ spt list examples/XA60/CHR-MDD.exar1
   #  scan                            sequence              TA  links
  --  ------------------------------  -----------------  -----  -----
...
*  9  SpinEchoFieldMap_AP             cmrr_mbep2d_se      0:32  (1>)
* 10  SpinEchoFieldMap_PA             cmrr_mbep2d_se      0:32  (>1)
...
* 21  dMRI_dir107_AP                  cmrr_mbep2d_diff    6:05  (2>)
* 22  dMRI_dir107_PA_FORTOPUP         cmrr_mbep2d_diff    0:19  (>2)
```

`summary` lists each set with what every target copies
(`CenterOfSlicesAndSaturationRegions`, `Slices`, ...). `list --link-options`
prints the same beside each `(>X)` mark, as in `(>1) Slices`. Both commands'
`--json` carry a `link_sets` array, and each linked `list` row a `links` mark
and, for a destination, a `link_group`. Numbering is always over the whole
protocol, so a listing narrowed with `--scan` still says which set a scan
belongs to.

### Pause steps

An archive's running order can hold pause steps -- operator instructions such
as "Pause for self-report and saliva collection" -- which a printout does not
print. `list --pauses` shows them where they fall, with no number, sequence or
time, so the scans keep the indices every `--scan` address uses and the total
is unchanged:

```
$ spt list examples/XA60/CHR-MDD.exar1 --pauses
...
* 10  SpinEchoFieldMap_PA                          cmrr_mbep2d_se      0:32  (>1)
      Pause for self-report and saliva collection  (pause)
  11  Localizer                                    gre                 0:09
      Count down with RA to start of scan          (pause)
* 12  reward1                                      cmrr_mbep2d_bold   13:16  (>1)
```

With `--json` the pauses come as a `pauses` array, each giving the index of
the scan it precedes. A listing narrowed with `--scan` shows none.

## Narrowing to one scan

Every command that reads a protocol takes `--scan`, so any of them can answer
about a single scan rather than the whole of it. The address is the one the
[comparison](compare.md#comparing-protocols) uses — a name, a zero-based index, or as much
of the path as it takes to name one, with `#2` for a name a protocol uses twice:

```sh
spt sequences backup.exar1 --scan "CMRR spectro scans/eja_svs_slaser" --explain
spt list      backup.exar1 --scan "Functional TOF/tof_cs_acc10.3 fast#3"
spt parse     protocol.pdf --scan SpinEchoFieldMap_AP#2 --stdout
spt archive   backup.exar1 --scan localizer_64ch_uncombined
```

It pays most on `archive`, whose parameter tree runs 514 to 2020 assignments a
scan — a whole-backup document is mostly the scans nobody asked about. Because a
scan address can name the protocol holding it, none of these needs `--program`
as well.

A narrowed scan keeps the index it really has, so a one-row listing still says
where in the protocol it sits. `--scan` is refused against a *directory* of
inputs, since an address names one scan of one protocol. And `diff` is the
exception: two inputs need a scan named per side, which is what `--left-scan`
and `--right-scan` are.

### Matching with a regular expression

Prefix any scan or protocol address with `re:` to make it a regular expression.
Each `/`-separated part is searched for in the name at its level, so it
matches anywhere in the name unless you anchor it with `^`/`$`. `(?i)` makes
that one part case-insensitive. The parts must still be the unbroken tail of the
path, exactly as for a plain address:

```sh
spt list      backup.exar1 --program "CMRR spectro scans" --scan "re:slaser|press"
spt sequences backup.exar1 --scan "re:^CMRR spectro/(?i)mpress"
spt archive   backup.exar1 --scan "re:^eja_svs_slaser$" --stdout
spt tree      backup.exar1 --program "re:^CMRR"
```

A pattern keeps **every** scan it matches wherever a command can report on
several: `list`, `summary`, `sequences`, `check`, `parse` and `archive`.
`archive` and `tree` also keep every protocol a `--program` pattern matches, and
`archive` keeps a scan pattern's matches across protocols. The other commands
read one protocol at a time, so a scan pattern matching in two protocols is
refused, and the refusal lists both. Where exactly one is needed, as on each
side of a `diff` or for `exar --program`, a pattern matching several is refused
with the list. Add `#n` to take the nth match.

A name can contain `/` (one backup holds `SSIP_NOEXPIRATION 6/2022`). Inside a
name, write it `\/`, in a plain address and in a pattern alike:
`--program 'SSIP_NOEXPIRATION 6\/2022'`, `--program 're:^TIB\/FIB'`. Every path
the tool prints, including `tree`'s drawing and the lists in its refusals, is
spelled that way, so it can be pasted back.

Only a prefixed address is a pattern. Real names contain metacharacters, as in
`Investigators (2)` and `tof_cs_acc10.3 fast`, and they keep matching literally
without escaping. A misspelled plain name is refused rather than silently
retried as a search.

## Summarizing a protocol

`summary` answers the same questions as `list` without a line per scan: how
big the protocol is, how long it runs, and what it runs.

```
$ spt summary examples/XA60/ELS2_20210802XA60.pdf
ELS2_20210802
examples/XA60/ELS2_20210802XA60.pdf (XA60)

  scans     15
  total TA  55:48
  longest   13:24 min  EmotionConflict_AP_CCF
  shortest      8 sec  SpinEchoFieldMap AP CCF

  7 distinct sequences -- 10 third-party, 0 unrecognized, 5 stock scans

    sequence  scans     TA
    --------  -----  -----
  * epfid         8  40:42  CMRR (University of Minnesota) -- multiband EPI, BOLD
  * epse          1   0:08  CMRR (University of Minnesota) -- multiband EPI, spin echo
  * tfl_me        1   6:02  MGH / A. A. Martinos Center -- MEMPRAGE -- multi-echo MPRAGE
    fl            2   0:36
    resolve       1   1:55
    tir           1   4:14
    tse           1   2:11

  * runs a third-party sequence, ? not accounted for by the catalog. Run
  'sequences --explain' for the evidence.
```

The first line is the protocol's own name rather than the file's — the label
on an archive's program node, or the protocol component of the path a printout
puts in every scan header. The scanner requires that name to be unique within
an exam, so it identifies the protocol; a file name is whatever someone called
the export afterwards.

The census is the part the per-scan listing cannot give. Fifteen scans run
seven distinct sequences, and one of them — CMRR's multiband BOLD — is eight
of those scans and 40 of the 56 minutes. Sequences that force a manual rebuild
lead the table, and within a verdict the ones that dominate the protocol lead.
The description is the catalog's attribution, printed only where a signature
actually matched: a sequence the export merely labels as not Siemens' has a
verdict but no identity, and the `*` already says that much.

A scan whose acquisition time the export does not print, or prints in a
spelling that cannot be read, is excluded from every total and counted
underneath rather than folded in as zero. A sum missing some of its scans is
marked `?`, and one missing all of them prints `?` instead of `0:00` — which
would claim the scans take no time rather than that nothing is known about how
long they take. This is the ordinary reason an archive totals a few seconds
under its own printout: the console stores no `lTotalScanTimeSec` for the
one-second setter scans.

`--json` emits the same findings for scripting — the counts per verdict, the
two extremes as scan rows, and the census with each entry's seconds and its
unreadable count. `--catalog` overlays extra signatures, `--program` picks one
protocol out of a multi-program archive, and the input may be a PDF, an
`.exar1` or JSON from `parse`, including one written with `--no-flatten`.

## Reading an `.exar1` archive

`archive` reads a Numaris/X protocol archive into hierarchical JSON, the way
`parse` reads a printout into JSON:

```
$ spt archive examples/XA60/Potpourri_P1.exar1
XA60 | 1 protocol | 18 scans -> examples/XA60/Potpourri_P1.exar1.json
```

The suffix is appended rather than replaced, because an archive and its export
share a stem — `Potpourri_P1.exar1` beside `Potpourri_P1.pdf` — and replacing
it would let a reading of one silently overwrite a parse of the other.
`--stdout` prints instead, `--out` names a destination, and `--no-ascconv`
drops the parameter tree, which is the bulk of the document at 514 to 2020
assignments a scan.

This archive JSON uses a `programs`/`steps` schema, unlike the `scans` schema
written by `parse`. Commands that accept parsed protocol JSON reject archive
JSON explicitly. Give `list`, `summary`, `check`, `diff`, or `exar` the original
`.exar1` where supported, selecting a protocol with `--program` (or
`--left-program` / `--right-program` for `diff`). The input supplying printed
parameters to `exar` must remain a PDF or its parsed JSON.

The document is not a parsed printout and does not pretend to be one. Four
things in it have no counterpart on the PDF side:

- **The whole parameter block.** A page prints what the console chose to
  display; the archive stores everything, in the classic XProtocol ASCCONV
  text. It is emitted as `ascconv`, nested by the structure its own key names
  describe, so `sSliceArray.asSlice[0].dThickness` reads as
  `.sSliceArray.asSlice["0"].dThickness`. Indices are decimal string keys
  rather than JSON list positions for two reasons that both come from the
  file: an array node also carries a `__attribute__` member, so it is not a
  pure sequence, and the arrays are sparse — `alTE[0]` and `alTE[3]` with
  nothing between — so list positions would either close the gaps or pad
  them. Values are kept as the literals the file spells: the console writes
  `0x1` for some flags and `1` for others, and normalizing that would make the
  document disagree with the file it describes.
- **The folder tree.** A printout gives one protocol's path in its header;
  the archive gives the whole tree it sits in. Each program and scan carries
  its `path`, and `directories` lists every folder. The tree is not in the
  node hierarchy it looks like it should be in -- an `EdfDirectory` carries no
  children and an `EdfProgram` no parent -- but in a child-to-parent map on
  the root node, so it is fully recoverable.
- **Prescription links.** One scan slaved to another's slices, centre, table
  position or adjustment volume is a console feature the printout does not
  record at all — a linked scan prints byte-identically to an unlinked one.
  Each program's `links` names the two scans, the menu group and the four
  flags beside it.
- **Who supplied the sequence.** The protocol names its binary under
  `%SiemensSeq%` or `%CustomerSeq%`, which is Siemens stating the sequence's
  owner rather than this tool inferring it. A Numaris/X printout gives only
  the kernel — `epfid` for anything built on gradient-echo EPI — so the
  archive identifies third-party sequences the printout of the same protocol
  cannot.

That last point is why `list`, `summary`, `sequences` and `check` accept an `.exar1`
wherever they accept a PDF. On the same protocol the archive leaves nothing
unaccounted for where the printout leaves four scans marked `?`:

```
$ spt sequences examples/XA60/Potpourri_P1.exar1
16 third-party, 0 unrecognized, 2 stock, of 18 scans
```

The compact views used by inventory and policy commands include Preview labels
plus characterized mapped ASCCONV quantities. A mapped ASCCONV value takes
precedence over stale Preview. This is still not an exhaustive reconstruction of
the PDF's controls: a policy can encounter missing labels where no mapping is
known. Use `archive` for the complete stored ASCCONV tree, `query` with `raw:`
for exact-key searches, and archive-to-archive `diff` for mapped and remaining
ASCCONV differences.

An archive may hold more than one protocol: an export taken at the exam or
region level rather than at a single one, which is what a scanner backup is.
Single-protocol commands refuse to guess in that case and name the choices,
so `--program` (or `--protocol`) says which to read. `tree`, `archive`, `query`,
and glossary searches can inspect multiple programs in an archive.


### Seeing what an archive holds

`tree` draws that folder tree the way the unix command of the same name draws
a directory, which is how to find out what is in an unfamiliar file without
rendering it:

```
$ spt tree examples/XA60/Frederick_P2/Frederick_P2.exar1
Root
└── Export
    └── Investigators - validated on FIT
        └── Frederick
            ├── ABCD_morphometry_20ch (4 scans)
            ├── ADMS_CCF (18 scans)
            ├── CMRR spectro scans (15 scans)
            ├── Mair test (74 scans)
            ...
            └── scanbuddy test (5 scans)

4 directories, 31 protocols, 453 scans
```

The hierarchy has two parallel sets of names, Siemens' and this centre's, and
they are synonyms level for level:

| Siemens | Local | Contains | In the tree above |
|---|---|---|---|
| Region | folder | exams / investigators | `Investigators - validated on FIT` |
| Exam | investigator | programs / protocols | `Frederick` |
| Program | protocol | scans | `ADMS_CCF`, `Mair test`, ... |
| scan | scan | one acquisition, one parameter set | shown with `--scans` |

A region is the highest level the console exports, and every archive seen so
far carries `Root/Export` above it; a printout shows the same path under a
different root (`\\Research\Investigators\Frederick\...`). Where an option
names a level, both spellings are accepted: `--program` and `--protocol` are
the same flag, as are `--left-program`/`--left-protocol` and
`--right-program`/`--right-protocol`. The paths printed here are exactly
the addresses `--program` and `--scan` accept, which is deliberate: the tree
is built from the same child-to-parent map every other command resolves an
address against.

Directories and protocols are sorted by name, because the order they are
stored in is not known to be the one the console displays. `--scans` descends
into each protocol, and there the order is the *running* order, which is
meaningful and is therefore left alone:

```
$ spt tree examples/XA60/CHR-MDD.exar1 --scans
Root
└── Export
    └── Investigators
        └── Millman
            └── CHR-MDD (23 scans)
                ├── Localizer
                ├── AAHScout
                ...
                ├── Do NOT add Raw Filter to 3D MPR [pause]
                ├── T1_MEMPRAGE_64ch_gr2
                ...
                └── dMRI_dir107_PA_FORTOPUP

4 directories, 1 protocol, 23 scans, 10 other steps
```

A step in the running order need not run anything: ten of this protocol's
thirty-three are instructions an operator put between scans, and the printout
does not list them as scans either. They are drawn in place and marked, and
they are counted apart from the scans.

`--program` restricts the tree to one protocol, keeping the folders above it
and dropping the ones that then lead nowhere. `--json` emits the same tree as
a document, `--out` writes it to a file, and `--no-counts` drops the closing
line.

These get large. A whole-scanner export -- 97 MB, 499 protocols across 61
directories, 8217 scans -- takes about four minutes and produces
68 MB of JSON with `--no-ascconv`, and several hundred megabytes without it.
Use `--program` to read one protocol out of such a file rather than rendering
all of it.

### Taking protocols out of an archive

`extract` builds a new archive holding only the protocols named, which is how
to take a few protocols out of a backup taken at the exam or region level:

```
$ spt extract examples/XA60/Frederick_P2/Frederick_P2.exar1 \
      --protocol MEMPRAGE --protocol "re:^CMRR" --out some.exar1
wrote some.exar1: 3 protocol(s), 33 scan(s)
  Root/Export/Investigators - validated on FIT/Frederick/CMRR test scans (17 scan(s))
  Root/Export/Investigators - validated on FIT/Frederick/CMRR spectro scans (15 scan(s))
  Root/Export/Investigators - validated on FIT/Frederick/MEMPRAGE (1 scan(s))
```

`--protocol` (or `--program`) repeats, and takes the same addresses `tree`
prints, including `re:` patterns that keep every protocol they match. Each
protocol is copied whole -- its scans in running order, pauses, prescription
links, and every protocol byte for byte -- under the same folder path, and the
folders that would then hold nothing are left out. The source is only read.
An existing `--out` is refused unless `--force` is given, and `--out` naming
the source is refused outright.

The protocols themselves are copied unchanged, but an archive assembled this
way has not yet been imported on a scanner, so only an import can confirm it
loads.

Writing parameters *into* an archive is the `exar` subcommand, which is a
different job with a much narrower guarantee — see `CLAUDE.md`.
