# Parse PDF exports and read JSON

Run these commands from the checkout to parse one sample, batch a directory,
or list the available release profiles.

~~~sh
spt parse examples/XA60/R01StressDyn.pdf --stdout
spt parse examples/ --out parsed/
spt versions
~~~

Run `spt parse --help` for all options. Common options include the following.

| Option | Meaning |
| --- | --- |
| `--out PATH` | Write JSON here. Alongside the input as `.json` by default; a directory in batch mode. |
| `--release {auto,VB17A,VE11C,XA30,XA60}` | Force a Siemens release profile. Default `auto`. |
| `--ocr {auto,always,never}` | Control the OCR fallback. Default `auto`. |
| `--dpi N` | Rasterization DPI for OCR pages. Default 300. |
| `--tesseract PATH` | Path to the tesseract binary, when it is installed off `PATH`. Same as `SIEMENS_PROTOCOL_TESSERACT`. |
| `--no-flatten` | Omit the flattened per-scan view (included by default). |
| `--emit-debug PATH` | Dump per-span geometry for tuning a new version. |
| `--stdout` | Write JSON to stdout instead of a file (single file only). |
| `--debug-timings` | Any subcommand, before or after it. Time the major operations -- reading and decoding archives, parsing PDFs, matching protocol and scan names, diffing, writing JSON and archives -- and print calls, total and mean for each to stderr on exit. Totals are inclusive, so a diff's row also counts the per-scan diffs listed beside it. |

## Output

```json
{
  "source_file": "examples/XA60/R01StressDyn.pdf",
  "software_version": "XA60",
  "detection": { "method": "header-string", "confidence": "high" },
  "scanner": "SIEMENS MAGNETOM 3.0T XR Numaris/X VA60A-0D4N",
  "page_count": 57,
  "scans": [
    {
      "index": 2,
      "name": "T1_MEMPRAGE_64ch",
      "path": "\\\\Research\\Investigators\\Belleau\\R01StressDyn\\T1_MEMPRAGE_64ch",
      "header": {
        "ta": "6:02 min",
        "coil_selection": "Manual",
        "voxel_size_mm": "1.0×1.0×1.0",
        "pat": "2",
        "rel_snr": "1.00",
        "sequence": "tfl_me"
      },
      "provenance": {
        "verdict": "third-party",
        "vendor": "MGH / A. A. Martinos Center",
        "family": "MEMPRAGE -- multi-echo MPRAGE",
        "signature": "memprage",
        "evidence": ["Special card prints Gradient moment factor, Readout trajectory"],
        "special_parameters": 5
      },
      "sections": {
        "Routine": { "Slab Group": "1", "Slices per Slab": "176" },
        "Contrast - Common": { "TR": "2530.0 ms", "TI": "1100 ms" }
      },
      "flat": {
        "TR": {
          "value": "2530.0 ms",
          "sections": ["Routine", "Contrast - Common", "Geometry - Common"],
          "conflict": false
        }
      },
      "pages": [7, 8, 9]
    }
  ]
}
```

Values are kept as raw strings. Splitting value from unit is deliberately left
to a later normalization layer, so the capture stays faithful to the printout.

## Parameters printed in several sections

Siemens prints many parameters more than once per scan — TR, FoV and slice
thickness are the usual suspects. `sections` keeps every occurrence under the
section it was printed in, so no reading is dropped.

`flat` then collapses each key to one entry and records where it came from:

* occurrences agree → `conflict: false` and the shared `value`;
* occurrences disagree → `conflict: true` and a `values` map of section to
  value, so the discrepancy is visible instead of one reading winning at
  random.

The CLI reports the conflict count per file. Those are worth reading before a
rebuild.

## Keys that repeat inside one section

A scan with three slice groups prints `Slice Group` three times, each followed
by its own indented `Slices` and `Distance Factor`. Dropping the repeats would
lose real readings, so second and later occurrences are suffixed positionally:

```json
{ "Slice Group": "1", "Slices": "5",
  "Slice Group #2": "2", "Slices #2": "1" }
```
