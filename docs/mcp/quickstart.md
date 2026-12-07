# Connect an AI assistant with MCP

Use this walkthrough to ask your assistant to inventory a bundled archive and
report its scan order. You need Python 3.10–3.14, Git, and a signed-in AI client
that can launch local MCP servers over standard input and output (stdio).
The client starts and stops the server as needed.

## 1. Install from the repository

Clone the repository and create a virtual environment in it.

~~~sh
git clone https://github.com/bbfrederick/protoparser.git
cd protoparser
~~~

On macOS or Linux:

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install '.[mcp]'
.venv/bin/spt --version
~~~

On Windows PowerShell:

~~~powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install '.[mcp]'
.\.venv\Scripts\spt.exe --version
~~~

If your shell selects a Python version outside the supported range, create the
environment with a specific version such as python3.13 or py -3.13.
Keep the absolute path to the installed executable. It ends in
protoparser/.venv/bin/spt on macOS and Linux or
protoparser\.venv\Scripts\spt.exe on Windows.

## 2. Choose an input folder

Use the checkout's examples/XA60 directory for the first run. Give it the
alias **examples** with `--root`. The assistant uses this alias and filenames
relative to that folder. Each additional folder needs its own `--root NAME=DIR`
argument. Use absolute paths for both the executable and directories, and
quote shell arguments that contain spaces.

This setup enables read-only tools. When you switch to your own exports,
choose a dedicated input folder. The server runs locally. Tool results may be
sent to the model provider under your client's data-handling settings.

On macOS or Linux, check that the server starts by running this from the
checkout, with empty input:

~~~sh
.venv/bin/spt mcp --root "examples=$PWD/examples/XA60" < /dev/null
~~~

On Windows, run this from the checkout in Command Prompt:

~~~bat
.venv\Scripts\spt.exe mcp --root "examples=%CD%\examples\XA60" < NUL
~~~

A successful check exits with status 0. Without input redirection the process
waits for MCP messages. Press Ctrl+C to stop a manual run.

## 3. Register the server with one client

Replace the example paths below with the absolute paths from steps 1 and 2.

### Claude Code

Run the command from the project where you plan to use the server.

~~~sh
claude mcp add --transport stdio siemens-protocol -- "/path/to/protoparser/.venv/bin/spt" mcp --root "examples=/path/to/protoparser/examples/XA60"
claude mcp list
~~~

Use `/mcp` inside Claude Code to check the connection. See the
[Claude Code MCP guide](https://code.claude.com/docs/en/mcp) for configuration scopes.

### Codex CLI

~~~sh
codex mcp add siemens-protocol -- "/path/to/protoparser/.venv/bin/spt" mcp --root "examples=/path/to/protoparser/examples/XA60"
codex mcp list
~~~

Open a local Codex session and run `/mcp` to check the connection. See the
[Codex MCP guide](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) for
other ways to configure a local stdio server.

### Claude Desktop or a client that accepts mcpServers JSON

In Claude Desktop, open **Settings → Desktop app** and click **Manage** next
to **Extensions**. Under **Local MCP servers**, click **Edit config**.
In the older settings layout, use **Settings → Developer → Edit Config**.

Add the following entry to `mcpServers`, keeping existing entries, then restart
the client.

~~~json
{
  "mcpServers": {
    "siemens-protocol": {
      "command": "/path/to/protoparser/.venv/bin/spt",
      "args": ["mcp", "--root", "examples=/path/to/protoparser/examples/XA60"]
    }
  }
}
~~~

On Windows use forward slashes in JSON, for example
"C:/work/protoparser/.venv/Scripts/spt.exe".
See the [Claude Desktop help guide](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)
for connection status and troubleshooting.

## 4. Ask your first question

> Use the siemens-protocol MCP server to list the protocol files it can see in
> the examples root. Is `Potpourri_P1.exar1` available?

The assistant should call `list_inputs` and find the file. If a client asks for
permission to use the tool, approve the read to continue. Then ask:

> Open `Potpourri_P1.exar1` in the examples root. List its program paths, then
> show me the scans of the first program in acquisition order, with each
> scan's name, sequence and duration.

The assistant should discover the program path with `inspect_archive` and use
`inspect_protocol` to read its inventory. The bundled program has 18
acquisitions. The first is `localizer_64ch_uncombined`, a 14-second `gre`
scan. For more examples, see [Natural-language workflows](workflows.md).

## Troubleshoot setup

| Symptom | Check |
| --- | --- |
| The server reports that it needs the MCP extra | Install `.[mcp]` into the same virtual environment as the configured spt executable. |
| It starts in the terminal but fails in the client | Run the configured command with empty input. Check that the executable path and input folder are absolute, and that the client can access both. |
| The server connects but the file is missing | Check the root alias, point it at examples/XA60, and ask for `list_inputs`. Discovery includes PDF and `.exar1` files. Supply the root-relative path directly for parsed JSON. |
| The server is missing from the tool list | Restart the client and check its local MCP configuration and tool controls. |
