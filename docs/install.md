# Install the CLI

## Set up a virtual environment

Linux, macOS and Windows, on Python 3.10 through 3.14. The package is pure
Python and its one dependency, PyMuPDF, ships wheels for all three, so nothing
is compiled and no system package is needed. If you would rather install
nothing at all, there is a container image — see
[Running from a container](cli/containers.md).

On Linux or macOS:

```sh
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

On Windows, in PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

The project is called spt. Use these names when running the CLI, installing
the Python distribution, or importing the library:

| | Name | Where it appears |
| --- | --- | --- |
| The command | **`spt`** | What you type: `spt parse ...` |
| The distribution | `siemens-protocol` | What you install: `pip install siemens-protocol` |
| The import | `siemens_protocol` | What you import: `import siemens_protocol` |

If a command is not found, check you are typing `spt` — the
package name is not the command name.

Installing puts that executable in `.venv/bin/` (`.venv\Scripts\` on Windows),
which is only on `PATH` while the environment is activated. Activating is what
the examples below assume. To skip activation, call it by its full path instead:

```sh
.venv/bin/spt parse protocol.pdf
```

To have the command everywhere without activating anything, install it as a
standalone tool, which puts it in a directory that is already on `PATH`:

```sh
uv tool install .        # or: pipx install .
```

## First read-only examples

From the repository root, with the environment activated, try the shipped XA60
examples:

```sh
# Read a PDF's acquisition inventory.
spt list examples/XA60/R01StressDyn.pdf

# Inspect the hierarchy in an archive.
spt tree examples/XA60/Potpourri_P1.exar1

# Discover known control names without providing a protocol file.
spt glossary --sequence cmrr_mbep2d_bold

# Search stored scans using displayed units.
spt query examples/XA60/Potpourri_P1.exar1 \
  --sequence cmrr_mbep2d_bold --where 'tr >= 500 ms'
```

These commands do not modify the inputs. For your own files, substitute their
paths; use `spt COMMAND --help` for the command's selectors and output options.
Before writing an archive, review the [editing policy](overview.md#current-limitations-and-editing-policy)
and [scanner-validation workflow](cli/validation.md).

## The OCR extra

The OCR fallback is the only part that needs anything outside Python, so it is
an optional extra rather than a dependency. Installing it is a two-step job: the
Python binding, then the tesseract binary itself.

```sh
pip install -e ".[ocr]"
```

| Platform | Install tesseract with |
| --- | --- |
| macOS | `brew install tesseract` |
| Debian, Ubuntu | `sudo apt install tesseract-ocr` |
| Fedora, RHEL | `sudo dnf install tesseract` |
| Windows | `winget install UB-Mannheim.TesseractOCR`, or `choco install tesseract` |

Install OCR for PDFs without usable embedded text, such as scanned paper
copies. The bundled exports have a native text layer. The default
`--ocr auto` uses OCR when needed and available. Use `--ocr always` to
test the OCR path or `--ocr never` to require native text.

The tool finds the binary on `PATH`, and failing that in the usual install
location for the platform — which is what makes a stock Windows install work,
since its installer writes to `C:\Program Files\Tesseract-OCR` and adds nothing
to `PATH`. If yours is somewhere else, name it:

```sh
spt parse protocol.pdf --ocr always --tesseract /opt/local/bin/tesseract
```

or set `SIEMENS_PROTOCOL_TESSERACT` to the same path once and leave it set.
