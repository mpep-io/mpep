# Connect mpep.io over MCP

mpep.io runs a hosted [Model Context Protocol](https://modelcontextprotocol.io)
server, so any MCP client can query the structured MPEP with one config block.
No install, no local server — just a URL and your key.

- **Endpoint:** `https://api.mpep.io/mcp`
- **Auth:** header `Authorization: Bearer YOUR_KEY` — [get a free key](https://mpep.io/keys)

The server exposes eight tools: `search`, `get_section`, `resolve_citation`,
`what_cites`, `read_case`, `get_form_paragraph`, `coverage`, `list_chapter`.

## Claude Code

```bash
claude mcp add mpep --transport http https://api.mpep.io/mcp \
  --header "Authorization: Bearer YOUR_KEY"
```

## Cursor — `~/.cursor/mcp.json`

```json
{
  "mcpServers": {
    "mpep": {
      "url": "https://api.mpep.io/mcp",
      "headers": { "Authorization": "Bearer YOUR_KEY" }
    }
  }
}
```

## VS Code — `.vscode/mcp.json`

```json
{
  "servers": {
    "mpep": {
      "type": "http",
      "url": "https://api.mpep.io/mcp",
      "headers": { "Authorization": "Bearer YOUR_KEY" }
    }
  }
}
```

## Cline / Windsurf

Use the same `mcpServers` shape as Cursor above (an entry with `url` and
`headers`).

## Claude Desktop and other stdio-only clients

Clients that only speak stdio can bridge to the remote server with the
community [`mcp-remote`](https://www.npmjs.com/package/mcp-remote) adapter.
In `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "mpep": {
      "command": "npx",
      "args": [
        "-y", "mcp-remote", "https://api.mpep.io/mcp",
        "--header", "Authorization: Bearer YOUR_KEY"
      ]
    }
  }
}
```

## Verify it

Once connected, ask your agent something like *"Use mpep to find where the
MPEP discusses KSR"* — it should call `what_cites` / `resolve_citation` and
return grounded section citations.
