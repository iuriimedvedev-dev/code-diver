# Deprecation status — 1.0.0 GA

The single Rust `code-diver` executable (**v1.0.0 GA**, 16 subcommands) is the
primary, supported product for installation, setup, local model supervision
(`daemon`), indexing (`index`, `update-index`), code inspection (`read`, `grep`,
`tree`, `symbols`, `info`), hybrid search (`search` with `--path-prefix`),
diagnostics (`doctor`, `config`), and local MCP integration (`mcp`, `serve`,
`shim`).

The Python package (`src/code_diver`), Python launch commands, and historical
research/evaluation harnesses are **deprecated for new local installations** and
remain in the repository as a **legacy prototype**:

- **Optional remote HTTP MCP + OAuth 2.1 / Kubernetes bridge:** Until network
  Streamable HTTP MCP + OAuth 2.1 / gRPC is ported to Rust, teams deploying a
  central shared HTTP/K8s search service may continue using the optional legacy
  Python server (`uv run code-diver serve`; see [http-mcp.md](http-mcp.md) and
  [cloud_k8s.md](deployment/cloud_k8s.md)).
- **Research & evaluation scripts:** Benchmark runners, meta-ranker training
  (`scripts/train_ce_meta_ranker.py`), and historical Mode B autonomous agent
  experiments remain in Python; v1.0.0 does not delete them or claim parity for
  every experimental command.

Existing deployments should validate their profiles, model identity, meta-ranker
weights (`artifacts/ce_meta_ranker/ce_meta_ranker.lgb.txt`), and Qdrant
collections before migrating.

Rust CI has no Python dependency, and `install.sh` defaults to `v1.0.0` (with
SHA256 verification, fail-soft installation of bundled meta-ranker weights, and
`CODE_DIVER_SKIP_SETUP=1` for headless/CI use). See [acceptance](acceptance.md)
and the dated [rewrite status](rust-rewrite/STATUS.md). Historical benchmark
versions are not the current product version and are intentionally preserved.
