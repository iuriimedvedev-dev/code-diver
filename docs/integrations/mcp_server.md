# Code Diver MCP Server

Code Diver (**v1.0.0 GA**) ships as a single Rust binary (`code-diver`) with a native Model Context Protocol (MCP) server. It lets AI agents in **OpenCode**, **Claude Desktop**, **Cursor**, **Windsurf**, and other MCP-compliant hosts perform subsecond hybrid semantic retrieval and sandboxed repository inspection with no Python, Node, or Docker runtime required.

---

## Capabilities (5 Read-Only Tools)

The Rust `code-diver` MCP server exposes **5 deterministic, read-only tools** (zero intermediate LLM calls):

| Tool | Parameters | Description |
| :--- | :--- | :--- |
| `code_diver_search` | `query` *(required, string, minLength 1)*, `limit` *(int, 1..=`candidate_limit`, default 10)*, `preview_chars` *(int, 0..=10000, default 400)*, `path_prefix` *(optional string, minLength 1)* | Subsecond hybrid retrieval (BM25 + dense vector + graph + 2-pass cross-encoder rerank + Stage-4 LightGBM meta-ranker). Returns ranked files with path, score, preview, and inclusive line range. Use `path_prefix` to restrict ranking to a repository-relative subtree. |
| `code_diver_read` | `file` *(required, string, minLength 1)*, `start_line` *(int, >= 1, default 1)*, `lines` *(int, 1..=400, default 100)* | Sandboxed numbered line reader for inspecting matched files without overflowing agent context. |
| `code_diver_symbols` | `path` *(optional string, minLength 1)*, `limit` *(int, 1..=1000, default 100)* | Lists source symbols (classes, functions, methods) with file path, signature, and line range. Scope to a specific file or directory with `path`. |
| `code_diver_tree` | `path` *(optional string, minLength 1)*, `depth` *(int, 1..=64, default 3)*, `limit` *(int, 1..=1000, default 100)* | Gitignore-aware repository directory tree bounded by depth and entry count. |
| `code_diver_info` | *(none)* | Reports the configured Qdrant collection, catalog/graph/model artifact paths and sizes, and index diagnostics. |

### Protocol Metadata & Intentional Scope

- **No `code_diver_grep` in MCP:** `code_diver_grep` was intentionally removed from the MCP tool surface — agents should use their host's native grep/ripgrep tool for exact literal or regex text search. The standalone CLI `code-diver grep` subcommand remains available, powered by parallel ripgrep crates (`grep-regex`, `grep-searcher`, `ignore::WalkParallel`).
- **`initialize` instructions:** On `initialize`, the server returns built-in `instructions` guiding agents to start with `code_diver_search` (optionally scoped with `path_prefix`), inspect matched files with `code_diver_read`, scope `code_diver_symbols` to specific files or directories, use `code_diver_tree` / `code_diver_info`, and use the host's native grep/ripgrep for exact text/regex search.
- **MCP `annotations` & strict schemas:** Every tool declares read-only MCP annotations (`readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`), parameter descriptions, `additionalProperties: false`, and explicit parameter caps.

---

## Primary Setup: Native Rust `code-diver mcp` (stdio)

Ensure `code-diver` (`v1.0.0`) is on your `PATH` (for example `~/.local/bin/code-diver` installed via `install.sh`).

### OpenCode (`~/.config/opencode/opencode.json` or project `.opencode/opencode.json`)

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

With an explicit repository root or config file:

```json
{
  "mcp": {
    "code-diver": {
      "command": "code-diver",
      "args": ["mcp", "--root", "/absolute/path/to/repo", "--config", "/absolute/path/to/config.toml"]
    }
  }
}
```

### Claude Desktop (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "code-diver": {
      "command": "code-diver",
      "args": ["mcp", "--root", "/absolute/path/to/repo"]
    }
  }
}
```

### Cursor (`.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "code-diver": {
      "command": "code-diver",
      "args": ["mcp"]
    }
  }
}
```

### Verify Standalone

Test readiness and launch the stdio MCP server directly:

```sh
code-diver doctor --json
code-diver mcp --root /path/to/repo
```

---

## Sharing one process between agent sessions: `serve` and `shim`

> **Two different `serve` commands.** The `serve` and `shim` commands below are subcommands of the native Rust `code-diver` (`v1.0.0`) binary and share one local search process over a **Unix socket** for stdio-only clients (while `code-diver daemon` supervises the local embedder and reranker `llama-server` processes). The optional legacy Python CLI (`uv run code-diver serve`) instead runs a **network** MCP Streamable HTTP + OAuth 2.1 server for remote/Kubernetes deployments; see [`docs/http-mcp.md`](../http-mcp.md).

`code-diver` offers two local ways to run the MCP server. Both answer the same methods (`initialize`, `tools/list`, `tools/call`, `ping`, `health`) with the exact same 5 read-only tools.

| Command | Process model | Use it when |
| :--- | :--- | :--- |
| `code-diver mcp` | One process per MCP client, speaks MCP on stdio | You run one agent session, or each client may load its own copy of the catalog and graph. This is the simplest setup. |
| `code-diver serve` | One long-lived process that listens on a Unix socket | Several agent sessions share one machine and you want to load the catalog, graph, and meta-ranker once and reload them without restarting clients. |
| `code-diver shim` | Stateless stdio process that forwards to a `serve` socket | The MCP client can only launch stdio servers and you run `serve`. |
| `code-diver daemon` | Supervises the local embedder and reranker (`llama-server`) | Not an MCP server. It is the model runtime that `mcp` and `serve` talk to. |

`serve` and `shim` are available on Unix systems only.

### Start the shared process

`serve` takes the same engine flags as `mcp` (`--catalog`, `--graph`, `--root`, `--config`, `--qdrant-collection`, ...) plus `--listen`:

```sh
code-diver serve --listen unix:<socket> --catalog <catalog> --graph <graph> --root <project-root>
```

The socket is created with mode `0600`, so only the same user can connect. Put it in a directory that only you can access. Optional limits: `--max-connections <n>` (default 32), `--reload-poll-secs <n>` (default 10, `0` disables polling), and `--reload-debounce-secs <n>` (default 2).

### Connect a client

Point the MCP client at `shim`:

```json
{
  "mcpServers": {
    "code-diver": {
      "command": "code-diver",
      "args": ["shim", "--socket", "<socket>"]
    }
  }
}
```

The same entry as a command line: `code-diver shim --socket <socket>`. The shim keeps no state and loads no index. It answers `initialize` and `ping` itself, so a client can always start; `tools/list` falls back to a built-in list while `serve` is away, and other requests are retried for a short time and then fail with an error that names the socket.

### Hot reload

`serve` reloads the catalog and graph without dropping connections:

- when either file changes on disk (checked every `--reload-poll-secs`, applied after the files stay unchanged for `--reload-debounce-secs`), and
- on `SIGHUP`: `kill -HUP <serve-pid>`.

If a reload fails, the previous data stays active and the error is reported by `health`.

### Health check

Send the `health` method to see whether the process is alive and which data it serves. `mcp` and `serve` report `pid`, `version`, and `items` (the number of catalog items). `serve` adds `connections`, `max_connections`, `uptime_s`, and the reload state: `generation`, `reload_count`, `catalog_stale`, and `last_reload_error`. `ping` returns an empty result.

### Read confinement

`code_diver_read` and the other inspection tools are confined to the project root (`--root`, or `--base-path`, or the working directory of the process). Use relative paths; absolute paths, `..` components, and symlinks that leave the root are refused.

---

## Optional / Legacy Python MCP Server (Remote HTTP + OAuth 2.1 / Legacy Stdio)

The Python package (`src/code_diver`) is deprecated for new local installations (see [`docs/DEPRECATION.md`](../DEPRECATION.md)), but remains available for optional **remote / Kubernetes** deployments until network HTTP MCP + OAuth 2.1 is ported to Rust:

- **Remote Streamable HTTP MCP + OAuth 2.1 / gRPC:** `uv run code-diver serve --host 0.0.0.0 --http-port 8000 --grpc-port 50051` — see [`docs/http-mcp.md`](../http-mcp.md) and [`docs/deployment/cloud_k8s.md`](../deployment/cloud_k8s.md).
- **Legacy Python stdio MCP (prototype only):** `uv run --directory /path/to/code-diver code-diver mcp code-diver.yml`.
