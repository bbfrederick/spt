# Development and parser design

## Versioning

The version lives in exactly one place: the git tag. There is no number in
`pyproject.toml`, none in `__init__.py`, and no `VERSION` file, so there is
nothing to keep in step and nothing that can drift. Releasing is one command:

```sh
git tag v0.2.0
git push --tags
```

Between tags, `setuptools-scm` derives a development version from the distance
to the last one, which makes an unreleased build obvious on sight:

```sh
$ spt --version
spt 0.2.1.dev3+g908a065      # 3 commits past v0.2.0
```

The same number reaches `siemens_protocol.__version__`, `pip show`, and the
Docker image label. Note that `--version` before a subcommand reports the
tool's version, while `--release` after one forces a Siemens release profile;
these were both spelled `--version` until the tool grew a version of its own,
and the old spelling still works but is no longer advertised.

One wrinkle worth knowing: `.git` is excluded from the Docker build context,
so `setuptools-scm` cannot read a tag there. `builddocker.sh` and the two
Docker workflows work out the version before the build and pass it in as a
build argument, which the Dockerfile hands to `setuptools-scm` through
`SETUPTOOLS_SCM_PRETEND_VERSION_FOR_SIEMENS_PROTOCOL`. They ask `setuptools-scm`
for it rather than reformatting `git describe`, because only its answer is
PEP 440 — a describe string such as `0.1.0-23-gabc1234` raises `InvalidVersion`
in the build backend and fails the image build outright. A build that skips the
argument is labelled `0.0.0.dev0+unknown` rather than borrowing the last real
release number.

## How it works

PDF in, JSON out, in five stages (`pipeline.py`):

1. **Load and inventory** (`extract/native.py`) — open with PyMuPDF, pull
   spans with geometry and font, compute a printable-character ratio per page.
2. **Text acquisition** — keep the native spans, or, for a page whose ratio is
   too low, rasterize and OCR it (`extract/ocr.py`). Both produce the same
   `Span` type, so nothing downstream knows or cares which path a page took.
3. **Layout reconstruction** (`layout/`) — split each page into its two
   columns, group spans into rows, pair labels with values, detect section
   titles, and emit an ordered `(section, key, value)` stream.
4. **Scan splitting** (`split.py`) — find the bordered header box that opens
   each scan and cut the page stream on it.
5. **Assembly** (`model.py`, `flatten.py`, `sequences/`) — build the scans,
   attach header metadata, identify what sequence each one runs, compute the
   flattened view, serialize.

Two layers sit on top of that output. `policy/` checks a protocol against
preferred values. For comparison, `diff.py` classifies differences,
`vocabulary/` maps each release's labels onto standard names, `vocabsuggest.py`
proposes and verifies those mappings, and `report.py` renders the result.

### Things that are easy to get wrong

These are the parts worth knowing about before changing a threshold.

**Header-box detection anchors on the summary line, not the path.** Read as
one wide line, an ordinary body row can look path-shaped — `1st Signal/Mode`
next to `None` reads as a slash-separated path. A candidate is accepted only
when the row carries at least two of the profile's header fields, which no
parameter row does.

**A long path wraps mid-word.** The formatter breaks
`.../slice_positioning-Angle to ACPC li` + `ne` with no separator, so the box
lines are concatenated without one. Words *within* a line are still
space-joined, which is what OCR needs.

**Rows group by vertical overlap, not by matching top edges.** An OCR'd hyphen
sits mid-line, so its box starts several points below the letters beside it;
a top-edge test splits `Contrast - Common` into two rows.

**Wrapped labels and wrapped values are merged by row pitch.** A continuation
line shares a table cell with the line above and is set tighter than the
column's normal pitch, which is what distinguishes
`Start measurement without further` + `preparation` from a new entry.

**Section titles are found by outdent, not by boldness.** Titles hang about
2.4pt left of the parameter labels. That offset is measured against rows that
certainly are parameters — the ones with a value beside them — so a column
containing no title cannot produce a false one. Font weight and the 10pt/8pt
size step are used as well, but only on native pages: OCR supplies neither,
and its row gaps scatter too widely to separate anything.

## Version flexibility

Everything version-specific lives in a `VersionProfile` (`profiles/`), which
declares only what differs: how to recognize the release, the grammar of the
header summary line, any header field recovered from a parameter instead, and
layout thresholds worth nudging. Profiles self-register; auto-detection scores
each against the first pages and `--release` always overrides.

The releases differ mainly in that header grammar:

```
VB17A  TA: 1:08   PAT: Off   Voxel size: 2.2×1.1×10.0 mm   Rel. SNR: 1.00   SIEMENS: gre
VE11C  TA: 6:02 PM: REF Voxel size: 1.0×1.0×1.0 mmPAT: 2 Rel. SNR: 1.00 : tfl_me
XA30   TA: 9 sec Coil Selection: Auto Voxel Size: 1.2×1.2×5.0 mm³ Acc:: None Rel. SNR: 1.00
XA60   TA: 6:02 min Coil Selection: Manual Voxel Size: 1.0×1.0×1.0 mm³ Acc:: 2 Rel. SNR: 1.00
```

Note `mmPAT:` with no space and `Acc::` with two colons. Rather than one
brittle regex per release, a profile lists its field labels in order and the
parser takes the text between each label and the next — spacing quirks stop
mattering. The Numaris/X releases omit the sequence binary from the box, so
their profiles recover it from the `Sequence Name` parameter via
`param_fallbacks`.

Spectroscopy prints a *volume of interest* where imaging prints a voxel size,
in every release:

```
VE11C  TA: 0:36 PM: REF VoI: 25 ×25 ×40 mmRel. SNR: 1.00 : svs_se
XA60   TA: 12 sec Coil Selection: Manual VoI: 25×25×22 mm³ Rel. SNR: 1.00
```

It is kept as its own `voi_mm` field rather than folded into
`voxel_size_mm`: a 25×25×22 mm acquisition volume and a 1×1×1 mm imaging
resolution are different quantities, and merging them would report a changed
voxel size whenever the acquisition type changed.

**Every label a release prints must be declared.** Because each field takes
the text running to the *next declared label*, an undeclared one is absorbed
by the field before it, along with everything after it. Undeclared `VoI:` did
not produce an empty field — it silently swallowed the SNR and the sequence
binary into `pm`. Two tests guard the class: no parsed header value may
contain a stray `:`, and every scan must report either a voxel size or a VoI.

XA30 and XA60 are both Numaris/X and share that grammar *verbatim*, so it is
declared once in `profiles/numaris_x.py` and each release module adds only its
version discriminator. They still differ in parameter vocabulary, which is
expressed in `vocabulary/*.json` rather than in the profile.

VB17A, the oldest release, has no `PM:` field, puts `PAT:` before the voxel size, and
introduces the sequence with a label naming its provenance — `SIEMENS:` for a stock
sequence, `USER:` for one built at the site. That provenance is kept as
`sequence_owner`, since it is the one place an export says whether a sequence is the
vendor's. It also lays its left column out differently and separates groups of
parameters with a drawn rule of dashes, so it carries its own `value_x_ratio`.

**Discriminators must be exact.** XA60 originally required `VA\d\d`, which also
matches `VA30A-03GR`; every XA30 export therefore detected as XA60 at *high*
confidence. Nothing failed loudly — the grammars are identical — but the
reported version was wrong and the wrong vocabulary was selected. Every profile
that scores at all is a detection candidate, so match the exact release number.

### Adding a release

0. Check what the release actually prints before writing anything: the header
   grammar, the column geometry, and where the contents page sits. VB17A differed
   in all three, and none of it was guessable from the other releases.
1. Copy `profiles/xa30.py`, give it a name and `require`/`reject` patterns. Add a
   rejection to `profiles/ve11c.py` as well — VE11C prints no version string, so it
   matches anything that merely names a MAGNETOM scanner. If
   it shares an existing family's header grammar, import that family's labels;
   otherwise declare its own `header_labels`.
2. Import it in `profiles/__init__.py`.
3. Add `vocabulary/<VERSION>.json`, even if it only repeats a sibling release —
   a test asserts every registered profile ships one.
4. Drop example PDFs in `examples/<VERSION>/` — the folder name is the
   ground-truth label the tests use.
5. Add hand-checked scan counts to `tests/test_scans.py` and generate snapshots
   with `SIEMENS_PROTOCOL_REGEN=1`.
4. Run `spt parse FILE --emit-debug geometry.json` and check the
   reported `value_x`, `row_pitch` and column bounds against the file. Adjust
   `LayoutConfig` on the profile only if they are off.

Core extraction, layout, splitting and output stay untouched.

## Tests

```sh
.venv/bin/pip install -e ".[test]"
.venv/bin/python -m pytest
```

The suite checks that auto-detection matches every example's folder name, that
scan counts and names match hand-checked expectations, that known values —
including ones printed in several sections — come through exactly, that
conflict detection fires on a constructed disagreement, and that forced OCR
recovers the same section structure as native text on the same page.

Two are worth calling out:

* **Token conservation** (`test_pipeline.py`) asserts that every body token on
  every page reappears in some key, value or section title. A mis-tuned
  threshold that drops readings cannot pass it quietly.
* **Golden snapshots** (`tests/golden/`) make a layout or profile change show
  up as a reviewable diff. Regenerate deliberately:

  ```sh
  SIEMENS_PROTOCOL_REGEN=1 .venv/bin/python -m pytest tests/test_golden.py
  ```

  Snapshots omit the flattened view, which is a pure function of `sections`
  and is tested directly, so the diffs stay about what changed.
* **Portability** (`test_portability.py`) covers the three things that differ
  by platform, without needing the platform: where the tesseract binary is
  found, what a redirected stdout can encode, and path separators anywhere a
  path is written into a file rather than merely used. Each drives the
  platform-dependent code through the seam the real platform would.

* **Sequence identification** (`test_sequences.py`) asserts the catalog's
  claims against every stored snapshot rather than against a frozen list, so
  a new example folder tightens the tests instead of editing them. The two
  that matter most are opposites: no scan printing a Special card is ever
  called `stock`, and no bare `epfid`/`epse` scan — a stock `ep2d_bold` — is
  ever claimed by CMRR. It also fails if a shipped signature matches nothing
  in the examples, since a signature no example exercises is one nothing
  verifies.

* **The browser front end** (`test_frontend.py`) executes `app.js` itself. It
  runs under `node:vm` against a small DOM in `tests/frontend/`, wired to a
  real server on a free port, and is driven the way a person drives it:
  clicking tabs, typing in fields, walking the file picker, pressing Run. What
  the page renders is compared against what the server sent it rather than
  against expectations written into the test, so adding a release or an example
  folder does not touch it. There is nothing to install — the tests skip
  without `node`, and CI fails if they do.

CI runs the suite on Linux, macOS and Windows against Python 3.10 and 3.14,
with tesseract installed on all three so the OCR fallback is exercised
everywhere rather than only on a developer's machine, and with the front-end
tests asserted to have run rather than skipped.

## Note on OCR

The design anticipated that XA60 exports render in a scrambled CID font and
would need OCR throughout. All nineteen example files — every release, header
boxes included — carry a clean native text layer at a printable ratio of 1.0,
so none of them takes the OCR path, and all values are exact. The fallback is
built, tested and wired to the printable-ratio check, and `--ocr always`
exercises it; it simply is not needed by these files.

Expect degraded fidelity when it does fire: 8pt raster text mis-reads
characters (`Auto`→`Auio`) and loses spacing (`A >> P`→`A>>P`). Scan splitting
survives, but names do not always: on an XA30 file under forced OCR, 12 of 14
scan names come back exact and 2 are lost because tesseract fails to read the
protocol path at all. Section *sets* also drift under OCR on every release,
since title detection leans on geometry the raster round trip perturbs.

## Future work

The main remaining work is broader parameter bounds/dependency validation,
scanner trials of copied and assembled protocols, more characterized UI mappings,
release-aware glossary support, runtime copy-link characterization, and genuine
VE11C/XA30 archive fixtures. See [TODO.md](https://github.com/bbfrederick/protoparser/blob/main/TODO.md) for the current priorities and
the distinction between implemented features and outstanding validation.
