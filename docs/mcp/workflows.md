# Natural-language workflows

After [connecting your assistant](quickstart.md), name the input root, source
file and desired result in your request. For comparisons, identify both sides
and the settings you care about.

## Prompts to try

| Task | Example request | MCP tools |
| --- | --- | --- |
| Inspect a PDF | In `R01StressDyn.pdf` under examples, list the scans in acquisition order and give their durations. | `list_inputs`, `inspect_protocol` |
| Search an archive | In `Potpourri_P1.exar1` under examples, find every CMRR BOLD scan with TR at least 500 ms. Include the exact program path, scan index and TR. | `inspect_archive`, `search_scans` |
| Compare archives | Compare `Potpourri_P1.exar1` with `Potpourri_P1_changed.exar1` under examples. Identify changed programs with their full paths. | `compare_archives` |
| Compare two scans | In `Potpourri_P1.exar1` under examples, list the scans in the first program, then compare the first two acquisitions. Group changed settings by section. | `inspect_archive`, `inspect_protocol`, `compare_protocols` |
| Look up a control | For sequence `cmrr_mbep2d_bold`, find the canonical name and units for repetition time and report the available mapping evidence. | `lookup_glossary` |

Use [Capabilities and limits](../overview.md) to check what evidence each export
format can provide. A PDF shows displayed settings. An archive can also expose
ordered pauses, copy-parameter links and stored values.

## File and scan references

A file reference has a root alias and a relative path, for example
{"root":"examples","path":"`Potpourri_P1.exar1`"}. Use `inspect_archive` to
discover exact program path components, then pass them as program in the
protocol reference. Inventories give a zero-based acquisition index and, for
archives, a separate `step_index` that includes pauses. Use an index to
disambiguate duplicate scan names.

## Queries and paging

Search and glossary tools accept typed selectors and parameter predicates.
Read the [query guide](../cli/search.md) for units, field names and the JSON
grammar. To inspect one scan's settings, use the parameters view of
`inspect_protocol`. Narrow the results by section or parameter name.

Lists in results use items, total and `next_offset`. To cover every match,
continue with `page.offset` set to `next_offset` until there is no next offset.
The default page size is 20, with a limit of 100. Use collection to select
another list, for example warnings or `sent_validation.findings`.

## Other read-only tools

- `list_profiles` reports supported release profiles.
- `check_protocol` checks a protocol against preferred values.
- `inspect_diffusion` reads stored [free-diffusion tables](../diffusion.md).
- `validate_archive` reports offline findings and the scanner observation checklist.
- `compare_scanner_return` compares a submitted candidate and scanner re-export
  using observation records. Put copies of both archives in an input root.
  See [Offline validation and scanner returns](../cli/validation.md).
