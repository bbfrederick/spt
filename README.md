# siemens-protocol

Inspect, search, compare, and prepare edits to Siemens MR protocols. The package
reads PDF printouts and `.exar1` archives. Its local MCP server lets an AI assistant
answer natural-language questions about protocol exports in folders you choose.

## Start here

- [Connect an AI assistant](docs/mcp/quickstart.md) and query a bundled sample
  in Claude Code, Claude Desktop, or Codex CLI.
- [Install the CLI](docs/install.md) to work directly with spt or launch its
  [browser interface](docs/cli/gui.md).
- [Browse the documentation](docs/index.md) for workflows, reference, and
  scanner validation.

Archive editing targets characterized XA60 controls and produces candidates for
scanner review. See [capabilities and limits](docs/overview.md).

## Build the documentation

In an activated Python environment, run:

~~~sh
python -m pip install -r docs/requirements.txt
python -m sphinx -W --keep-going -b html docs docs/_build/html
~~~

Open docs/_build/html/index.html in a browser. The repository includes
[Read the Docs configuration](.readthedocs.yaml) for hosting the Sphinx site.
