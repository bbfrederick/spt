# Claude skills

Two agent skills ship with the package: `siemens-protocol`, for working with
the `spt` command line, and `siemens-protocol-mcp`, for driving the
[MCP server](quickstart.md). Install them where Claude Code looks for
skills:

```bash
spt skill list                  # what ships, with each skill's description
spt skill install               # every skill, into ~/.claude/skills
spt skill install --project     # into ./.claude/skills, for this project only
spt skill install siemens-protocol-mcp --dest DIR
```

Rerun it after upgrading the package so the skills match the installed tools.
An installed copy that differs from the shipped one -- someone edited it -- is
left alone and reported; `--force` overwrites it, keeping any files added
beside it. For the Claude apps, zip an installed skill's folder and upload it
under Settings -> Capabilities -> Skills.
