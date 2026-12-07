# Review and export XA60 archive changes

The local server runs in read-only mode by default. To stage and export new
XA60 candidates, create a separate output directory and append
`--output-dir` and its absolute path to the client's server arguments. The
directory must already exist and be disjoint from all input roots. Restart
the client after updating the configuration.

## Stage a candidate

Ask the assistant to identify the archive, exact program path and scan before
it calls `review_archive_change`. The tool accepts patch, assemble and extract
requests. A patch needs an explicit scan selector or parameter predicate.
Assembly uses [ordered donor operations](../cli/edit.md). Extraction uses
exact program paths.

For example, with the sample archive connected:

> In `Potpourri_P1.exar1` under examples, locate a CMRR BOLD scan with TR
> 650 ms. Show its full program path and acquisition index. Stage a patch
> changing only that scan's TR to 2 s, then show the review findings. Wait for
> me before exporting.

## Inspect the review and export

Review the summary and manifest, including which scans were selected and
whether the candidate passed the supported checks. Use `inspect_review` to page
through details, including `serialized_semantic_validation.findings`. After
reviewing the result, ask the assistant to export the reviewed candidate under
a new `.exar1` basename. The client manages any tool approval prompts.

`export_archive` writes the staged bytes identified by the review's SHA-256.
The source stays intact and every export requires an unused filename.
A successful export consumes the review. Unused reviews expire after
30 minutes or at server shutdown.

## Verify on the target scanner

Offline findings cover the package's supported checks. Establish scanner
acceptance through console import and observations, comparison with the
scanner re-export, and representative acquisition tests.
Follow [Offline validation and scanner returns](../cli/validation.md).
