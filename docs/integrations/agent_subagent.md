# Code Diver Subagent Configuration

Code Diver includes a ready-to-use subagent definition designed for **OpenCode**, **Claude Desktop / Claude Code**, and other multi-agent frameworks.

This subagent equips the AI system with Code Diver's 5 read-only MCP tools (`code_diver_search`, `code_diver_read`, `code_diver_symbols`, `code_diver_tree`, `code_diver_info`) so large code-discovery tasks stay isolated from main reasoning loops.

---

## Installation

### In OpenCode

Copy or symlink the definition file into your OpenCode agents directory:

```bash
# Option A: Global user-level agent
mkdir -p ~/.config/opencode/agent
cp integrations/opencode/code-diver.md ~/.config/opencode/agent/code-diver.md

# Option B: Project-level agent (committed with your repo)
mkdir -p .opencode/agents
cp integrations/opencode/code-diver.md .opencode/agents/code-diver.md
```

Ensure the native Rust `code-diver` MCP server is declared in your `opencode.json`:

```json
{
  "mcp": {
    "code-diver": {
      "command": "code-diver",
      "args": ["mcp"]
    }
  }
}
```

For multiple concurrent sessions sharing one loaded index over a Unix socket, see [`serve` and `shim`](mcp_server.md#sharing-one-process-between-agent-sessions-serve-and-shim).

---

## How It Works

The subagent follows a 4-step disciplined retrieval loop:
1. **Subsecond Discovery**: Uses `code_diver_search` (optionally scoped with `path_prefix`) for hybrid semantic/lexical retrieval, and the host's native `grep`/ripgrep tool for exact literal or regex lookups.
2. **Structural Inspection**: Queries `code_diver_symbols` (scoped to matched files or directories) and `code_diver_tree` to inspect classes, methods, and repository layout without loading full source files.
3. **Bounded Reading**: Reads exact line spans with `code_diver_read` (`file`, `start_line`, `lines`) to verify logic and implementation details.
4. **Synthesized Report**: Returns exact file paths (`path:start_line-end_line`), concise architectural roles, and verified findings back to the main agent.
