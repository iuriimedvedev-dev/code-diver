# Rust rewrite status

## M6 distribution — 0.5.0, 2026-10-07

Rust-only Ubuntu/macOS CI and four-target checksummed release packaging are
implemented. Linux targets use cross; publication requires a version tag and all
matrix builds. Nine shell acceptance mocks pass (full sequence plus eight injected
failures), checking owned-process cleanup and secret safety. Real-machine shared
collection acceptance, four-target compilation and publication have **not** been
run by this distribution task. `actionlint` is unavailable; workflows were
carefully reviewed. See [acceptance](../acceptance.md) and
[deprecation status](../DEPRECATION.md). Older dated results below are historical.

Mandatory CLI CI validates only `native/code_diver_search_bin`: fmt, all-targets
Clippy/tests and mock acceptance on stock Rust runners, without Python. The legacy
`native/code_diver_search` PyO3 extension is optional and separately validated by
its maintainers with Python/PyO3 prerequisites; its uncached PyO3 dependency prevents
offline validation here and is not a CLI release gate. Both crates remain 0.5.0.

## M5b local runtime automation — 2026-10-07

**Implemented locally; final offline QA passes; release publication remains pending.**
Final QA ran from `native/code_diver_search_bin`: `cargo fmt --check`,
`cargo clippy --offline --all-targets -- -D warnings`, and `cargo test --offline`
with default parallelism all passed. Exact execution count: **894 passed**, zero
failed/ignored/measured/filtered, across 17 test binaries. This supersedes the
provisional 883/884/888 totals; repeated module tests in distinct binaries count
as executions, not unique tests. Offline release build passed; `code-diver` is
**14,161,424 bytes**. `shellcheck install.sh`, installer executable permission,
and `git diff --check` passed. The macOS release was exercised with real cached models;
the four-target release workflow is implementation, not evidence of four successful
builds or a shipped release. Historical milestone results below remain dated.

### Implemented commands and integration

- `setup`: profile/config resolution, platform and minimum llama-server build
  checks, explicit `--llama-server`, verified/resumable model cache, private shared
  key references, user-service planning, shared artifacts, additive host registration
  and final doctor. Controls: `--profile`, `--yes`, `--dry-run`, `--key-file`,
  `--no-register`, `--uninstall`, and `--purge` (requires uninstall). Existing
  models are retained on ordinary uninstall; purge removes only recorded ownership.
- `daemon --foreground`: loopback OpenAI-compatible `/v1/embeddings`,
  `/v1/rerank`, `/v1/models`, `/health`; lazy supervised children, idle stop,
  crash restart, bounded concurrency/timeouts, JSON/Host checks and rotating logs
  (default 20 MiB, three retained files). Failures are explicit 503/504, never
  empty success or silently degraded reranking; oversized requests return 400.
- Runtime controls shared by setup/daemon/update-index include `--config`,
  `--port` (alias `--daemon-port`), `--threads`, `--idle-timeout-secs`,
  `--request-timeout-secs`, `--reranker-ctx`, `--embedder-ctx`,
  `--embedder-batch`, `--embedder-ubatch`, `--batch`, `--ubatch`,
  `--model-manifest`, `--qdrant-url`, `--collection`, `--artifact-url`,
  `--index-name`. Settings precedence is flags > env > file > defaults;
  `config show` redacts secrets. Search/MCP/index resolve configured runtime
  endpoints; MCP/index autostart follows configuration, with `--autostart=false`
  available on the search settings surface.
- `update-index` (with `--dry-run` preview): authenticated catalog/graph/metadata/meta-ranker
  downloads, checksum/model compatibility validation, range resumption and
  atomic snapshot publication. The current symlink switches only after a verified,
  synced generation; `.<index-name>-previous` retains the prior rollback path.
  Setup/update ownership records and locks protect scoped uninstall. Receipts
  are persisted under locks; a crash before the receipt can leave limited unowned
  residue, which is conservatively retained rather than guessed to be owned.
- `doctor` / `doctor --json`: timed PASS/FAIL and repair hints for runtime,
  models, embedding norm/dimensions, short/long rerank, Qdrant collection/model,
  artifacts/freshness, detected hosts and resource warnings; nonzero on FAIL.
  launchd user agents and systemd `--user` units are implemented, without sudo.
  Claude Code, opencode, Codex and Gemini adapters use additive managed entries,
  backups/diff previews and ownership-aware removal.
- Installer selects macOS/Linux arm64/x86_64 archives, verifies SHA256, installs
  to `~/.local/bin` and invokes setup. Release workflow defines all four targets,
  checksummed archives and tag-gated publication. **Assets are not published;
  non-current-macOS target compilation has not been demonstrated here.**

### Owner-measured settings and model identity

The owner's measured settings supersede older `np4` preferences, M5's preserved
parallel recommendation below and the addendum's older ctx4096 text: reranker
**ctx16384, batch4096, ubatch4096, no explicit `--parallel`**; embedder
**ctx5120, batch2560, ubatch2560**, pooling last (reranker pooling rank).
Minimum llama-server build is 9430; embedding dimension is 1024.

| Cached model | Bytes | Embedded manifest SHA256 |
|---|---:|---|
| Qwen3-Embedding-0.6B-Q8_0.gguf | 639150592 | `06507c7b42688469c4e7298b0a1e16deff06caf291cf0a5b278c308249c3e439` |
| Qwen3-Reranker-0.6B-Q4_K_M.gguf | 396476288 | `c04f5f5657c52e04538c455e8c62817db3d3b795b39e9f547f8581510445f075` |

No new production dependencies: existing crates and native framework interfaces
are reused; Cargo additions are test targets only. Secrets remain named env,
0600-file or keychain references; setup uses the same reference for Qdrant and
artifacts. macOS retrieval uses `/usr/bin/security` with no secret argv; writes
use the Security framework behind the fakeable store trait, not password argv
or an unverified stdin assumption. Model HTTPS CDN redirects strip authorization
on cross-origin hops; public DNS addresses are checked and pinned, with verified
TLS via the existing rustls/platform-verifier stack. Artifact/profile credential
policies remain distinct from the model CDN policy.

### Latest isolated real-model smoke

Source: latest section of `.tmp/runtime-smoke/report.md`, not its superseded runs.
Real llama-server 9430 and cached models were hash/size verified. All state used
isolated `CODE_DIVER_HOME`; protected `HOME` was never changed. Managers and host
adapters were fakes, Qdrant/artifacts loopback fixtures with dummy credentials.
No real keychain, host secret, host registration, OS service or installation was
exercised. Owned daemon/children/mocks were cleaned up. Raw evidence stays ignored
and uncommitted under `.tmp`; only these summarized measurements belong in docs.

| Measurement | Cold / warm or recovery seconds |
|---|---:|
| Embedding, 1024 dimensions and unit norm | 1.449 / 0.048 |
| 64-document rerank, 64 results | 4.195 / 1.782 |
| Embedder SIGKILL to first successful request | 0.705 |
| Reranker SIGKILL to eventual successful second request | 0.920 |

Post-64-document/doctor RSS snapshots: daemon **10640 KiB**, embedder
**1260528 KiB**, reranker **4128592 KiB**, total **5399760 KiB**. These are
individual samples, not latency percentiles, peak RSS or GPU-memory measurements.
The immediate first rerank request after SIGKILL returned explicit safe **503
`backend_unavailable`** (0.139s); this is valid fail-fast behavior, not immediate
successful recovery and not degraded results. Health remained 200. Frontend and
real backend oversized rerank now return sanitized 400. Exact 3300-token input
rejection is observed, but the embedding character cap triggers first: no exact
token-limit boundary claim. Rotation at 512 bytes produced at most three files
per role, each within the cap; prior small Range-resume test remains evidence.

### Remaining validation / release gates

- Graph parser's first nested neighbor-pair bug is reported resolved, with four
  regression tests. The earlier graph smoke anomaly is superseded by this fix.
- `--no-register` opt-out is resolved: setup's internal doctor explicitly reports
  registration SKIP; standalone doctor still reports FAIL for missing registration.
  No-host setup/repeat/doctor pass; dry-run preserves every scratch-file hash and
  uninstall retains preexisting models.
- One-command interactive profile prompting was tested with PTY and hidden input.
  Full mock acceptance now includes MCP `tools/list`, search and uninstall;
  these fixtures do not establish real-host or real-vector-search acceptance.
- Default meta-ranker resolution is reported fixed through main's ranker projection.
  Live smoke doctor PASS still used a supported `CODE_DIVER_MODEL` override;
  live default resolution without that override remains unverified.
- The intermittent updater-lock issue is resolved by explicit unlock on drop,
  including inherited open-file descriptions. Its regression passes in both
  binary unit suites; final default-parallel QA passes. One full run is not a
  repeated stress/stability guarantee.
- No full-fleet target builds, real launchd/systemd/keychain/host tests, clean-user
  registered MCP plus real scratch vector search, or external auth/TLS acceptance
  is established by loopback fixtures. No fresh multi-GB CDN download was needed.
- Final QA verified the count directly from all test-result summaries and owns
  scoped logical commits. Release publication and push are not part of this task.
  The one-page/no-internals constraint applies to colleague-facing guidance,
  not these engineering status, decision, plan and session records.

## M5 configuration, metadata and health validation — 2026-10-07

Historical M5 checkpoint (superseded by M5b above): M5 is implemented;
**M5b runtime automation was not yet implemented**. Final joined validation
reported by implementation/QA: `cargo fmt --check`, all-target Clippy
`-D warnings`, tests (**554 executions**) and build pass. This supersedes the
earlier M4 test total below; historical measurements remain dated evidence.
Final acceptance independently reran fmt, offline all-target Clippy, offline
native tests (554 passed, zero failed/ignored), harness self-test and diff-check.

### Implemented surface

- Query/document embedding prefixes resolve through flags, environment, config,
  profile and index metadata, with an empty legacy fallback. Profile/metadata
  prefixes are preserved; Python also honors configured prefixes, so this is
  not a claim that Python embeds unprefixed text. `config show` redacts secrets.
- Index metadata supports the actual schema 2, hyphenated filename and ISO/unix
  timestamps. Model, dimension and collection mismatches are refused; explicit
  prefix overrides warn, and artifact hashes are checked.
- Required reranking defaults to true for MCP and doctor. CLI search remains
  optional, with `--no-require-rerank` available. Failures in either reranking
  pass are explicit rather than silently presented as successful reranking.
- Doctor supplies timed checks, JSON output and exit status 1 on failure.
  Daemon supervision, setup and MCP registration remain M5b work; the current
  doctor is not proof of the full runtime addendum's acceptance.
- Long-pair CE correction requires physical batch and microbatch
  (`batch`/`ubatch`) **at least 4096** while preserving the manifest-tested
  parallel settings. Omitting parallel settings is not the fix. No live service
  changes were made during this validation.

### Paired prefix measurement

Warm persistent MCP, candidate count 34, alternating OFF/ON across 80 queries
per arm; all 160 calls confirmed reranking, with zero calls excluded. ON used
the exact prefix `Represent this code search query for retrieving relevant files: `
(including its trailing space).

| Query prefix | Hit@1 | Hit@5 | Hit@10 | Mean / p50 / p95 latency ms |
|---|---:|---:|---:|---:|
| OFF | 49/80 (61.25%) | 69/80 (86.25%) | 74/80 (92.50%) | 4570 / 4450 / 6445 |
| ON | 49/80 (61.25%) | 68/80 (85.00%) | 73/80 (91.25%) | 4571 / 4608 / 6425 |

The supplied reference 62.5% / 86.2% / 93.8% is not identical to this repeat.
The paired arms differ by one query at Hit@5 and Hit@10; no statistical
superiority is established. Recommend the measured empty fallback for legacy
indexes without metadata, and the recorded prefix when profile/metadata exists,
not an unconditional prefix change for existing indexes.

### Real-service evidence and limits

- Local/cloud `code_diver_medium`: **13 PASS / 2 FAIL, exit 1**. Missing metadata
  and long-pair CE HTTP 500 remain failures; short rerank, embedder, Qdrant 1024
  dimensions and stored-model checks passed. No local metadata was fabricated.
- Cloud medium-repo with the wrong GGUF model: **11 PASS / 4 FAIL, exit 1**, including
  stored-model mismatch and embedder HTTP 404. GGUF metadata with an MLX model
  was rejected with an actionable model-mismatch error. These are
  non-green real-service checks, not evidence that the automated suite failed.
- External graph stayed unchanged: 118376 bytes, SHA-256
  `704c2ee82dbf1df8571d205d2b481040be5d9a3fd6ad3f84c0fb52b8788b81f4`;
  manifest 118408 bytes, SHA-256
  `c3413237ee19f0e2f375990ba44eaa10b609e0bc116b9172537997ba52b950cc`.
- Evidence outputs remain uncommitted under `.tmp`. A read-only cloud credential
  appeared in tool execution environment metadata despite environment-only
  retrieval; it was unset by the agent and requires operator rotation. No
  credential is reproduced here.

## M4 independent read-only runtime validation — 2026-10-07

M4 surface is implemented: six tools, sandboxed bounded inspection, protocol
negotiation/ping/error shapes, lazy search and independent inspection concurrency,
Cargo version, search metadata/previews/truncation and degradation warnings.
Final independent `cargo fmt --check`, offline all-target Clippy `-D warnings`
and offline tests pass: **533 executions**, zero failed/ignored:
175 + 175 + 6 + 5 + 82 + 11 + 6 + 1 + 72. Earlier 627/629 counts were arithmetic
errors, not authoritative totals. The two binaries repeat shared module tests.
Offline release build previously passed in **32.62s**; latest regenerated
evidence includes the joined token-interning and exposed-ordering-score fixes.
Actual Node stdio runs:
`node scripts/m4-validation.mjs`; evidence remains ignored in `.tmp/m4-qa/`.

Latest medium-repo run (16,450 items, 49,619,641 catalog bytes; collection
`code_diver_medium`, live info reports 49,006 points):

| Call | Latency ms | JSON-RPC output bytes, including newline |
|---|---:|---:|
| initialize | 826.668 | 176 |
| tools/list (six tools) | 0.171 | 1707 |
| ping | 0.088 | 37 |
| read | 2.544 | 252 |
| grep | 2.678 | 244 |
| symbols | 5.883 | 1314 |
| tree | 7.336 | 206 |
| info | 70.175 | 633 |
| hostile traversal path | 0.184 | 151 |
| hostile absolute path | 0.134 | 152 |
| hostile empty query | 0.079 | 121 |
| hostile malformed regex | 0.102 | 140 |
| hostile negative lines | 0.095 | 122 |
| hostile limit=35 | 0.161 | 194 |
| read during first search | 1.016 | 397 |
| first search, five results/80-character previews | 5180.097 | 2379 |
| warm repeated search, five results/no previews | 3211.235 | 1882 |
| 10,000-character query, three results | 13324.470 | 1200 |
| huge lines=1,000,000,000, safely capped | 1.512 | 23931 |

Absolute/traversal paths, empty query, malformed regex, negative lines and
limit=35 all returned MCP `isError:true`, not protocol errors (0.079–0.184ms,
121–194 bytes). Full per-call measurements and responses are in `medium.json`.
Version is 0.4.5; valid calls passed. Search has real non-null CE scores and an
explicit missing-meta warning; long query additionally warns embedding truncated
to 480 characters. No service restart, Qdrant mutation or Python run.

| Catalog | Lazy MCP ready ms | Catalog load ms | Idle RSS bytes | Load-complete RSS bytes | Sampled loading/first-search peak bytes | Postsearch sampled peak bytes |
|---|---:|---:|---:|---:|---:|---:|
| Medium-repo 16,450 | 828.508 | 257.454 | 17,809,408 | 117,751,808 | 137,871,360 | 139,575,296 |
| IntelliJ 135,404 | 20.483 | 4077.046 | 9,551,872 | 1,611,481,088 | 1,753,448,448 | 1,753,481,216 |

RSS uses `/bin/ps -o rss= -p <owned child>` every 100ms (KiB converted to
bytes), not an OS high-water mark; load duration is parent-observed stderr
Loading/Loaded timestamps. Load-complete sampling can overlap subsequent work.
IntelliJ initialize/tools-list/ping took 19.531/0.122/0.060ms and 176/1707/37
bytes. First stress search took 8876.702ms/1763 bytes; simultaneous read
1.403ms/396 bytes. Parent-observed first search: medium-repo 5180.245ms,
IntelliJ8876.776ms. Latest medium-repo readiness exceeds 0.5s; previous faster runs
do not establish a consistent readiness guarantee.
Legacy BM25 duplication removal/lazy build and exact catalog-wide shared token
interning are implemented; serialization, case, multiplicity and scores are
preserved. Candidate-content cloning remains. Against pre-interning postsearch
baselines218497024/3014705152 bytes, reductions are approximately36.1%/41.8%.
**No 50% reduction claim. Medium-repo meets <1GB; IntelliJ remains >1GB.** Catalog load
increased from131.660/1972.884ms; memory improvements trade allocation/hash work
for shared storage. These sampled comparisons are not universal guarantees.

### Resolved score contract and remaining validation limits

- Exposed `score` now follows the existing final comparator without reordering
  IDs. Regenerated long-query scores are
  `[0.2787063419818878, 0.25131291151046753, 0.23123851418495175]`;
  actual `node scripts/m4-score-check.mjs` passes, assertion unchanged.
- Embedding token budget uses conservative UTF-8 bytes including prefix, not
  exact model tokenizer parity; lexical/CE/meta retain the full query.
- Symbol ranges retain bounded lexical/declaration heuristics. Python uses
  indentation/decorators, not CPython AST; complex multiline signatures,
  strings and continuation constructs remain exact-range parity limitations.
- READY's model and binary point into the forbidden main checkout. Used this
  worktree binary, no model, worktree inspection/base root; medium-repo source was not
  read outside its authorized artifact directory. Source line ranges/previews
  therefore use catalog fallback, not real medium-repo source validation.
- IntelliJ artifact `.tmp/m2c-intellij.jsonl` is accessible and has 135,404 lines.
  Used a local empty graph and required medium-repo collection for memory stress only:
  returned medium-repo vector paths are NOT IntelliJ retrieval/parity evidence. Initial
  stress attempt failed without an explicit graph; supplied local empty graph.
- No 80-query Hit@k or live meta-ranking parity claimed; retained golden tests
  cover synthetic ordering, not full live retrieval parity. Binary/UTF-8/symlink,
  cancellation, oversized protocol records and CE outage are covered by the
  reported automated suite, not independently repeated against live services.
- A report-only whole-file Node read exceeded its string-size limit; `wc -l`
  verified the catalog count without loading it into a JavaScript string.

M3 core implementation and shared transport are complete and independently
validated. Full SPEC acceptance is not claimed: token audit candidate counts are
estimates, not exact tokenizer parity; the synthetic request fixture is manually
derived, not an independently recorded Python request. Final QA authorizes logical
commits only, with no push or committed scratch/data outputs.

## Authoritative independent final QA — 2026-10-07

- After implementation join, actual fmt check, offline all-target Clippy
  `-D warnings`, offline tests and build passed: **364 executions / 191 distinct
  tests**, zero failures/ignored. Log: `.tmp/m3-qa/join-test.log`.
- Actual `.tmp/m3-qa/final-tls.mjs` repeat confirms `search --config` rejects
  untrusted HTTPS by default; custom CA and insecure mode each return five
  reranked results, with two real CE calls each. Insecure warnings present;
  embedding/Qdrant credentials isolated and no credentials sent to CE.
  **The earlier CE TLS blocker is closed.** Evidence: `final-tls/auth-tls.json`
  and `.tmp/m3-qa/join-tls-transcript.log`. The JSON now records this latest run;
  earlier failure history remains below and in `final-tls-transcript.log`.
- Script also repeated initial60, unchanged0/0/0 with untouched local outputs,
  changed model/prefix rejection, edit/delete retained60 and prune58. Owned
  `zz_m3_4532ebf57edf` deleted and verified HTTP404. Existing collections untouched;
  no restarts, Python execution, Rust edits or commits by QA.
- Prior medium-repo dry-run evidence retained; transport correction cannot alter its
  scanner/content diff. Remaining M3 evidence gaps: exact tokenizer parity and
  an independently recorded Python request fixture only. 80-query evaluation
  is not a user requirement. Historical unresolved states below are superseded.

## Final M3 transport correction — 2026-10-07

- Supersedes the open TLS/flakiness defects in the joined QA section below.
  Credential-free CE now uses the shared CA/insecure/redirect client policy.
  Loopback HTTPS search regression checks strict rejection, CA and insecure
  success, actual CE calls, isolated service credentials and insecure warnings.
  CA search failed at CE before the fix. Test requires Node and OpenSSL.
- Confirmed mock root cause: macOS accepted sockets inherited nonblocking mode;
  delayed headers caused empty/incomplete responses and connection resets.
  Delayed-header reproducer failed before restoring blocking accepted sockets.
  Handlers have bounded read/write timeouts and are joined at server teardown.
  Timeout test retains its diagnostic/no-write/time-bound assertions, now using
  100ms requests versus 500ms server delay rather than 5ms versus 50ms.
- fmt, offline all-target Clippy `-D warnings`, full offline tests and diff-check
  pass: **191 distinct / 364 executions**, zero failures/ignored. Contention
  stress: 24 M3 suites, four concurrently, **264/264 executions passed**; the
  same stress reproduced transport failures before the fix.
  Full suite repeat passed another 364 executions; HTTPS targeted repeat 5/5.
- No commits, Python execution, real-service writes or QA artifact modifications.
  Parent must join implementation before independent live TLS smoke repeat via
  `.tmp/m3-qa/final-tls.mjs` (QA owns artifacts and scratch cleanup).

## Final joined M3 QA — 2026-10-07

- Actual fmt and offline all-target Clippy `-D warnings` passed. Full offline
  tests first failed three M3 cases (retry HTTP503, search connectivity, timeout
  diagnostic); serial M3 rerun passed all 10. Default-parallel full rerun passed
  **362 executions / 189 distinct tests**, zero failed/ignored. Flakiness remains
  unresolved; logs: `.tmp/m3-qa/final-test{,-repeat}.log`.
- Fresh live smoke without the send-dimensions workaround passed: 30 files/six
  languages, initial 60/0/0, unchanged 0/0/0 (catalog/graph hashes and mtimes
  unchanged), edit/delete 0/2/2 retaining 60, prune 0/0/2 leaving 58, five reranked
  results. Changed prefix/model apply now rejects explicitly. Evidence:
  `.tmp/m3-qa/final/summary.json`.
- **Open defect:** `search --config` through a local HTTPS forwarding proxy
  rejects untrusted TLS correctly; custom CA and insecure mode reach embedding
  and Qdrant with isolated credentials, but CE reranking fails TLS in both modes
  before reaching the proxy. End-to-end shared TLS acceptance is NOT passed.
  Reproducer `.tmp/m3-qa/final-tls.mjs`; evidence `final-tls/auth-tls.json`.
- Both owned collections `zz_m3_6419c0f66fb3` and `zz_m3_569bc3de3616` deleted
  and verified HTTP404. Existing collections untouched; no service restarts,
  Python execution, Rust edits or commits by QA.
- Prior medium-repo dry-run evidence retained, not rerun: 16,532 items, 2,669 dedicated
  files; added82/changed8225/deleted32556/unchanged8225 against49006 points.
  Request-dimensions/profile/search changes do not change scanner/content diff.
  Independent Python wire oracle and exact tokenizer remain open. The user did
  not require an 80-query retrieval evaluation; scratch search is the QA scope.

## M1 — 2026-10-07

Code commits: `d1d4a4d` (strict lint/format cleanup), `f1169c3` (M1 builder/tests).
Corrective commits: `dd25dbc` (fixture location), `b22e465` (schema/diagnostics),
`b8f84c6` (fail-fast config and direct load tests).

Implemented catalog-only indexing, deterministic ignore-aware scanner, summary and
manifest templates, generic/Markdown symbols, SHA1 IDs, tokenized fields, config
switches, JSONL comparison, synthetic template goldens and CLI tests. Both
`code-diver` and compatibility `code_diver_search_bin` binaries are built. Existing
search/MCP CLI behavior is retained. Network/index upsert and dedicated extractors
are not part of M1.

Validation (offline, macOS; Cargo toolchain 1.98.1):

```sh
cd native/code_diver_search_bin
cargo fmt --check
cargo clippy --offline --all-targets -- -D warnings
cargo test --offline
```

Independent initial QA confirmed 106 distinct tests / 210 executions. After
corrections, 108 unit tests per binary plus 3 CLI integration tests passed:
**111 distinct tests, 219 executions**. The suite includes 38 catalog-builder unit
tests. The hidden-directory
and noncompact-summary regressions were first reproduced failing, then fixed.
Formatting and mechanical lint cleanups in the existing crate are necessary for
the required crate-wide checks; no ranking logic was intentionally changed.

### Measured medium-repo parity

Read-only root: `<medium-repo>`; current HEAD
`b88c2267f7ea2289813ad1695ffa858ec1867707`. Reference:
`tmp/rust-medium/rust_catalog.jsonl`, 16450 items. Its generation revision is not
known; the current working tree was scanned without changing it.

From this worktree root:

```sh
BIN=native/code_diver_search_bin/target/debug/code-diver
MEDIUM_REPO=<medium-repo>
mkdir -p .tmp/m1
"$BIN" index --catalog-only --root "$MEDIUM_REPO" --out .tmp/m1/medium.jsonl \
  --config "$MEDIUM_REPO/.code-diver/code-diver-medium.yml"
"$BIN" catalog-compare --reference "$MEDIUM_REPO/tmp/rust-medium/rust_catalog.jsonl" \
  --built .tmp/m1/medium.jsonl --path-prefix kb/ --lane generic
"$BIN" catalog-compare --reference "$MEDIUM_REPO/tmp/rust-medium/rust_catalog.jsonl" \
  --built .tmp/m1/medium.jsonl --lane generic
```

| Measurement | Reference | Built | Shared IDs | Equal content | Equal tokens |
|---|---:|---:|---:|---:|---:|
| kb/, generic | 1242 | 1242 | 1242/1242 | 1242/1242 | 1242/1242 |
| Whole root, generic, SPEC hidden inclusion | 11116 | 11194 | 11116/11116 | 11116/11116 | 11116/11116 |
| Whole root, generic, Python enumeration replay | 11116 | 11116 | 11116/11116 | 11116/11116 | 11116/11116 |

Default/config scan: 16532 items, 8266 files, **2669 dedicated-language files**
using generic fallback (no claim of M2 content parity). There are 82 new items
from 41 `.github` files: 78 generic items and 4 dedicated items. The Python
reference omitted these despite including `.github/**`, because its rg command
never enables hidden traversal. The SPEC explicitly requires hidden traversal
when included, so the strict whole-root comparison **exits 1** for these extras.
There are no missing reference IDs and no generic content/token differences.
Whole generic IDs are **not 100% equal overall**: 11116 reference versus 11194
built. Preserve SPEC 5.1 hidden inclusion, not an acceptance workaround or filter.
Comparator output now samples extra IDs and diagnoses content sections,
first token fields and metadata with path/ID and reference/built values. Missing
or wrong-typed required token/symbol arrays fail JSONL loading, even on both sides.

Python enumeration replay (supplemental investigation only, **not acceptance**;
deliberately does not request hidden inclusion):

```sh
"$BIN" index --catalog-only --root "$MEDIUM_REPO" \
  --out .tmp/m1/medium-python-enumeration.jsonl \
  --config "$MEDIUM_REPO/.code-diver/code-diver-medium.yml" \
  --include 'repos/**' --include 'kb/**'
"$BIN" catalog-compare --reference "$MEDIUM_REPO/tmp/rust-medium/rust_catalog.jsonl" \
  --built .tmp/m1/medium-python-enumeration.jsonl --lane generic
```

Replay previously produced exactly 16450 items; reference dedicated files: 2667
(default Rust: 2669). Compare exited 0;
name/kind/path and embed500 text also match 11116/11116. Real catalog outputs
remain uncommitted under `.tmp/m1/` only. No Python, services or network were used.

### Remaining acceptance questions / limitations

- Owner acceptance is needed for the explicitly included hidden-file difference.
- Scanner YAML supports the existing block mapping/list format and flow lists,
  quoted strings, booleans, integers and nulls. Anchors/tags/multiline scanner
  values are rejected explicitly; full YAML support remains open. No cached YAML
  crate was available on corrective review and fetching dependencies was forbidden.
  Unsupported inline scanner mappings, duplicate sections, nested scanner values,
  unknown scanner keys and wrong-typed settings fail fast. Direct `load_config`
  tests cover all supported builder settings and caps, both compact modes,
  max-symbol limits and the tokenization switch. TOML parsing is supported;
  complete application configuration is not an M1 claim.
- Synthetic goldens are manually transcribed from the read-only Python templates,
  **not Python-generated frozen catalogs** (Python generation was prohibited).
  They live in `native/code_diver_search_bin/tests/fixtures/` (2890 bytes including
  provenance README, below 200KB). Existing medium-repo reference is the independent
  oracle; synthetic fixture independence remains limited.
- M1 does not implement global config/env precedence, config-root path expansion,
  graph generation or embeddings/upserts; these remain later milestones.
- Generic manifest symbol-surface mode is supported; dedicated JVM surface
  templates and declaration-derived purposes/terms remain M2.

M1 code and corrections are locally validated with these explicit acceptance gaps;
do not mark all SPEC acceptance criteria complete. Initial independent QA completed;
parent must join this corrective worker before any final independent re-review.

## M2a — 2026-10-07

Implemented dedicated Go and TS/JS shallow extractors, generic fallback when a
dedicated result is empty, all eight TS/JS routing suffixes, and `catalog-compare`
lanes `go` and `ts-js`. Synthetic goldens and routing/comparison tests are included.
M2a implementation and medium-repo QA are complete; secondary-repo acceptance is blocked.

Actual offline validation passed: `cargo fmt`, then
`cargo clippy --offline --all-targets -- -D warnings` and `cargo test --offline`.
After removing two redundant agent-created standalone TS harness sources,
`cargo fmt --check`, Clippy and tests passed again. Counts: **126 unit tests per
binary + 4 integration tests = 130 distinct tests / 256 executions**, no failures
or ignored tests. Duplicate-ID stderr is expected from a negative integration
test. All retained fixtures total **7735 bytes**, below 200 KB.

### Measured M2a medium-repo parity

Same read-only medium-repo root, HEAD and reference as M1 above; the reference generation
revision remains unknown. Exact STATUS scanner config, not blanket includes:

```sh
BIN=native/code_diver_search_bin/target/debug/code-diver
MEDIUM_REPO=<medium-repo>
mkdir -p .tmp/m2a
"$BIN" index --catalog-only --root "$MEDIUM_REPO" --out .tmp/m2a/medium.jsonl \
  --config "$MEDIUM_REPO/.code-diver/code-diver-medium.yml"
"$BIN" catalog-compare --reference "$MEDIUM_REPO/tmp/rust-medium/rust_catalog.jsonl" \
  --built .tmp/m2a/medium.jsonl --lane go
"$BIN" catalog-compare --reference "$MEDIUM_REPO/tmp/rust-medium/rust_catalog.jsonl" \
  --built .tmp/m2a/medium.jsonl --lane ts-js
```

| Lane | Reference/built files | Reference/built items | IDs | Content | Tokens | Embed first500 |
|---|---:|---:|---:|---:|---:|---:|
| Go | 2038/2038 | 4076/4076 | 100% | 100% | 100% | 100% |
| TS/JS | 507/507 | 1014/1014 | 100% | 100% | 100% | 100% |
| TS subset | 491/491 | 982/982 | 100% | 100% | 100% | 100% |

TS/JS contains 491 `.ts`, 14 `.js` and 2 `.mjs` files, explaining the expected
TS491 count. Both CLI comparisons exit 0. No unmatched M2a categories exist.
Read-only JSON analysis checked every shared field; see PARITY.md for the
whole-catalog differences and the independent first500 definition.

### Secondary-repo blocker (not parity)

`<secondary-repo>/.code-diver` and its requested
`rust_catalog.jsonl` do not exist (`stat` evidence). No matching scanner config
was found in root inspection or tracked code-diver paths. Reference comparison
cannot run; restore/provide the reference and its config before acceptance.

Supplemental default-config build only:

```sh
"$BIN" index --catalog-only --root <secondary-repo> \
  --out .tmp/m2a/secondary-current-default-1000.jsonl \
  --tokenize-content-chars 1000
```

This produced 9220 items / 4610 files, including Go 6/3 and TS/JS 7284/3642.
The requested cutoff is **2026-10-04**, not 2024. Excluding mtime at or after
`2026-10-05T00:00:00+02:00` (end of that local calendar day) removes 182 files,
including 160 TS/JS and zero Go. Eligible totals are 8856 items / 4428 files;
TS/JS 6964/3482, Go 6/3. These are eligibility counts, **not parity**. Copies and
checkouts can alter mtime; this heuristic cannot establish snapshot identity.
Outputs remain uncommitted under `.tmp/m2a/` and Cargo `target`; no network,
services, external writes or Python code-diver/strategy execution were used.

## M2b — Python and Rust, 2026-10-07

Implemented case-insensitive `.py/.pyi` and `.rs` symbol dispatch and comparator
lanes `python` and `rust`, preserving generic fallback for empty dedicated results.
Python uses a dependency-free tolerant token/suite parser; Rust ports the Python
strategy's shallow line regexes, not a Rust grammar. Limitations and rationale
are recorded in DECISIONS.md; this is not a full Python AST compatibility claim.

Agent 5 reported green offline validation: `cargo test --offline
catalog_builder::symbols` (35 focused tests), `cargo test --offline --test
catalog_cli` (5 integrations), `cargo fmt`, `cargo fmt --check`,
`cargo clippy --offline --all-targets -- -D warnings`, and `cargo test --offline`.
Full suite: **142 unit tests per binary + 5 integrations = 147 distinct tests /
289 executions**. Python and Rust each have 8 lane unit tests; the Rust golden
contains 21 symbols. Goldens are manually reference-derived, not Python-executed.
These are prior worker results, not tests rerun by this documentation update.

### Measured M2b medium-repo evidence

Same read-only root/config/reference as above; reference source revision is
unpinned and freshness unknown. Agent 5 built 16532 records against 16450 in the
reference, with full-content tokenization:

```sh
BIN=native/code_diver_search_bin/target/debug/code-diver
MEDIUM_REPO=<medium-repo>
"$BIN" index --catalog-only --root "$MEDIUM_REPO" \
  --config "$MEDIUM_REPO/.code-diver/code-diver-medium.yml" --out .tmp/m2b/medium-native.jsonl
"$BIN" catalog-compare --reference "$MEDIUM_REPO/tmp/rust-medium/rust_catalog.jsonl" \
  --built .tmp/m2b/medium-native.jsonl --lane python
"$BIN" catalog-compare --reference "$MEDIUM_REPO/tmp/rust-medium/rust_catalog.jsonl" \
  --built .tmp/m2b/medium-native.jsonl --lane rust
```

Python: reference **122 files / 244 records**, built **124 files / 248 records**.
All 244 common IDs match in content, every token field, embed500, name, kind and
path (**244/244, 100%**). No missing IDs; four extras are summary/manifest pairs
for `repos/sre/.github/actions/changed-files/check.py` and `test_check.py`.
Strict whole-lane ID-set equality is **not 100%**; comparison exits 1. Preserve
SPEC hidden traversal rather than filter extras. Per-category counts: PARITY.md.

Scoped include-directory inspection after standard exclusions found **126 `.py`
files, zero `.pyi`, zero `.rs`**. Two empty files,
`repos/sre-docs/tests/__init__.py` and `tests/sources/__init__.py`, produce no
records, leaving 124 built Python files. Raw recursive counts were 47319 `.py`,
2602 `.pyi`, 110 `.rs`; those include excluded temporary/virtualenv trees and
are irrelevant to the roughly 120 scoped files. All 110 Rust files are under
excluded `tmp/`.

Medium-repo and IntelliJ references both contain **zero Rust records** (IntelliJ also
has zero Python records). Medium-repo's empty Rust comparison exits 0 but establishes
no nonempty real-world Rust parity; only golden/unit/integration validation is
available. Required next verification: a nonempty pinned Rust reference/config,
Python reference snapshot/freshness confirmation and hidden-coverage acceptance,
broader Python grammar/decorator/Unicode cases, plus existing M1/M2a blockers.
**Not all SPEC gates are met.** Local data/build outputs remain uncommitted under
`.tmp/m2b/` and Cargo `target`; no network, services, external writes or Python
code-diver execution. This documentation pass ran only `git diff --check`.

## M2c — JVM and C/C++, 2026-10-07

Implemented dedicated JVM/C/C++ extraction, JVM summary purpose/terms and manifest
surface integration, case-insensitive routing, comparator lanes and strict lane
isolation tests. Java/Kotlin/Kotlin scripts are dedicated; Scala stays generic.
Manual reference-derived fixtures are not Python-generated catalogs.
**Implementation is available; the >=99% real-reference target is NOT achieved
and M2c acceptance is not complete.**

Joined worker validation: fmt-check, offline all-target Clippy with `-D warnings`,
offline tests and release build green. The saved test log confirms **163 unit
tests per binary x 2 + 6 integrations = 332 executions / 169 distinct tests**,
zero failures or ignored tests. This documentation pass does not rerun Cargo.

IntelliJ full-root build: **136152 reference / 135404 built records**. Closest
scanner configuration is `configs/intellij/intellij-h66b-budget.yml` in the
read-only Python code-diver checkout; literal exact config identity is unproven.
The duplicate champion has identical scanner settings. Reference source revision
and freshness are unknown. JVM has 128706 reference / 129138 built / 125984 common
records, 2722 missing and 3154 extra. Common content is **93.0721%**, tokens
**93.0952%**, first500 embedding text **98.7721%**. Strict JVM comparison fails;
C/C++ is 0/0 and supplies no real-reference coverage. See PARITY.md for all counts
and examples, not a stale-reference waiver of acceptance.

An independent stdlib script replayed current Python rules without importing or
executing code-diver: zero audited-section differences across 64569 JVM files.
All 8728 common-content mismatches match current rules; 6296 have demonstrably
absent old source rows, while 2432 remain historically unattributed. Current-rule
agreement cannot prove the historical reference/config was generated identically.

Build elapsed **30.86s**, maximum RSS **2934030336 bytes (2.73 GiB)**. Existing
whole-catalog retention remains a limitation: 46271283 token Strings require
1.11 GB of headers alone; retained payload floor is 1.58 GiB before allocator,
capacity and other overhead. Streaming is needed, outside this milestone's scope.
Reports/catalogs/build outputs remain ignored and uncommitted under `.tmp/` and
Cargo `target`. Obtain pinned source/config and nonempty C/C++ evidence, resolve
historical attribution and meet the real-reference target before acceptance;
earlier milestone blockers also remain open.

## M3 — 2026-10-07

Core end-to-end implementation and joined independent scratch-service QA are
available; **full SPEC acceptance is not complete**. No commits were made.
Implementation made no real-service writes; QA mutated only owned scratch collections.

`index` now scans, writes catalog and an empty JSONL graph, compares Qdrant and
defaults to dry-run. `--apply` requires a collection explicitly on the command
line even when config/env supplies one. Missing collections are created with the
first embedding's size and Cosine distance. Bounded embedding workers (default 2,
range 1..32), bounded batches, three transient attempts with 100/200ms backoff,
request timeouts, stderr progress, dimension/index validation and waited Qdrant
upserts/deletes are implemented. Prune requires `--apply --prune`; deletion counts
are printed first. Unchanged runs issue only collection/scroll reads and preserve
catalog/graph contents and mtimes. Lock: `<catalog>.lock`, released on ordinary
success/error; a crashed process can leave a stale lock requiring manual checking.

Credentials use sensitive headers and redacted Debug values; Qdrant gets api-key
and optional bearer, the embedder only its bearer. TLS is verified by default,
additional PEM CA bundles are supported, insecure mode warns and redirects are
limited to the same origin. Transport/status errors do not echo URLs, response
bodies or credentials. Index options use CLI > CODE_DIVER env > config > defaults;
QDRANT_API_KEY, EMBEDDING_API_KEY, SSL_CERT_FILE and configured api_key_env aliases
are supported. YAML service block mappings and TOML embedding/storage/indexing
sections are read; root/catalog/graph_path/CA paths resolve relative to config,
with ~/ expansion. Scanner behavior is unchanged.

The removed hard-coded IntelliJ collection is replaced by no default throughout
the crate. Legacy `--index-update` remains read-only; its `--apply` now fails with
a migration hint to the safe `index --apply --collection` surface, rather than
retaining implicit deletion. Search ranking was not changed.

Embedding request JSON follows the Python float-array body, document prefix and
two truncation stages. Fixture provenance is honest: the synthetic request was
manually transcribed from the Python functions, not captured by running Python.
No cached Qwen tokenizer was integrated; Rust implements the character fallback
`min(max_input_chars, max(1, max_input_tokens-margin)*3)` at both stages (margin
default 32). At defaults the final cap is **1440 Unicode characters**, not 2000.
`--audit-embed-text` reports item/total/max character counts and the token budget,
explicitly marking estimates as non-exact. Exact tokenizer boundary parity is
not claimed, and dense code may still exceed a server token window.

Validation run from this worktree (offline Cargo; loopback mocks only):

```sh
cargo fmt --manifest-path native/code_diver_search_bin/Cargo.toml
cargo clippy --offline --manifest-path native/code_diver_search_bin/Cargo.toml --all-targets -- -D warnings
cargo test --offline --manifest-path native/code_diver_search_bin/Cargo.toml --quiet
git diff --check
```

Post-QA integration counts: **173 unit tests per binary + 16 integrations = 189 distinct tests,
362 executions**, zero failures or ignored tests on the final run. The original 4 CLI tests cover dry
run/create/upsert/auth/503 retry, unchanged/edit/delete +/- prune, dimensions/401
sanitization, bounded timeout and 300 items in 128/128/44 point batches. Nine new
unit tests cover body parity, Unicode/prefix budgets, response validation, lock,
config/path types, redaction/CA rejection and cross-origin credential isolation.
The apply-without-collection test was observed failing before implementation.
Concurrency initially exposed a mock idle-connection bug; the mock was fixed to
handle connections concurrently and the complete suite rerun successfully.
Two additional regressions first failed before the fix: changed embedding model
silently succeeded, and default requests sent optional dimensions. Both now pass.
One full correction run had an intermittent incremental mock transport failure;
targeted backtrace rerun and the subsequent full suite passed without weakened tests.
Its root cause remains unconfirmed.

### Joined independent QA evidence

Source: `.tmp/m3-qa/REPORT.md` and its referenced artifacts; these are QA results,
not implementation-agent reexecution. QA's baseline passed 182 distinct tests /
354 executions. Thirty synthetic files across six languages produced initial
60/0/0, unchanged 0/0/0, edit/delete without prune 0/2/2, and prune 0/0/2.
There were 58 final points and five cross-encoder-reranked scratch search results.
All four owned scratch collections were confirmed HTTP 404 after cleanup.
TLS verified: default untrusted leaf rejected, explicit insecure warned/succeeded,
and a proper signed leaf with explicit CA bundle succeeded.
Medium-repo read-only scan produced 16,532 items against 49,006 existing points:
82 added, 8,225 changed, 32,556 deleted, 8,225 unchanged. This is not permission
to apply/prune the medium-repo collection and not a retrieval/catalog parity proof.

### Profile safety correction

`<catalog>.embedding-profile.json` stores versioned non-secret preparation settings,
root, endpoints, collection, provider/model, document prefix, dimensions policy and
character/token budgets. Apply to nonempty collections requires an identical
sidecar and matching live provider/model metadata; otherwise it fails before any
remote writes with an explicit new-collection/new-catalog migration instruction.
Dry-run warns that content counts do not establish embedding compatibility.
The sidecar is persisted before initial writes to allow partial-run resumption;
missing/corrupt sidecars are not silently adopted. Point payload shape is unchanged.
Optional request dimensions now default off, matching Python's supported explicit
`send_dimensions=false` mode; supplied dimensions still validate returned vectors.
Collection vector size still comes from the first successful embedding.

### Remaining M3 acceptance / QA handoff

- QA joined before this correction. QA retains `.tmp` ownership. Correction
  validation used loopback mocks only; existing collections remain untouched.
- Scratch search suffices for the requested smoke; no 80-query run was requested
  for this correction and no Hit@k measurement is claimed.
- YAML is still a scoped reader, not a complete YAML parser: anchors, multiline
  strings, inline service mappings and nested service values are unsupported.
  Scanner unknown keys retain M1 fail-fast behavior; embedding/indexing unknown
  scalar keys warn. Search and MCP now share service config/env/auth/TLS settings;
  doctor and legacy dry-run retain their old configuration surface. Graph remains
  empty; production graph weight is 0.0.
- Content diff remains incremental; incompatible/unverified embedding profiles
  now fail on apply instead of silently returning 0/0/0. Migration requires a new
  collection and catalog; this is not an in-place forced-reembedding command.
  Full catalog retention and non-atomic catalog file replacement remain existing
  scalability/durability limitations. Exact Qwen counts remain open; recognized
  context-overflow HTTP 400 splits batches into individual inputs and allows two
  character-halving retries per item. Ordinary 4xx errors fail without retry.
- Exact audit item-would-differ counts require an independent tokenizer/request
  oracle; audit explicitly prints `would_differ_from_python=unknown`, not zero.
  Repository filename search found only the existing manual request fixture;
  independently recorded Python request parity remains unmet. No Python was run.
- Catalog-adjacent locks do not serialize separate catalogs aimed at
  the same collection; the specified catalog lock was intentionally used.

### Shared search integration correction

Search (including MCP's flattened search settings) accepts `--config` or
`CODE_DIVER_CONFIG`, with CLI > CODE_DIVER env > config > defaults for Qdrant and
embedding URLs/model/query prefix/credentials. Explicit default URLs still win
over config. Catalog/graph/config CA paths resolve relative to configuration.
Service URLs reject inline credentials/query/fragment. Separate verified-TLS
clients prevent Qdrant/embedder credentials leaking to each other or the CE.
Query embedding sends the configured model and float encoding, applies the query
prefix before the same estimated character budget, and caches by prepared query,
URL and configured model. Search ranking and CE query text are unchanged.

Index and search share bounded overflow handling: retry only recognized context
HTTP 400 bodies (never log bodies), split batches, then shrink each failed item
at most twice. Python's split/retry structure is preserved, but halving Unicode
characters is not exact tokenizer/budget parity. Tests first reproduced missing
overflow retries; success, exhaustion/no-upsert/redaction now pass.

Audit adds `estimated_threshold_candidates`: the number of stage-one prepared
items whose prefix-inclusive characters exceed `(max_input_tokens-margin)*3`
(effective token budget at least one). This is a measurable heuristic candidate
count, not an exact Python would-differ count. Repository asset search found no
tokenizer JSON; no new tokenizer dependencies/assets were fetched. Only the manual
request fixture was located; the independent Python recording requirement remains
unmet under the no-Python-execution constraint.

Final QA repeat: rerun the Cargo commands above, then fresh owned scratch index
initial/unchanged/edit/delete/prune/search and the existing TLS smoke using shared
search `--config`. Confirm changed model/prefix fail migration before writes and
all scratch collections are cleaned to 404. Never apply/prune existing medium-repo.
## Acceptance update — 2026-10-07 (owner)

Fresh Python-built references (scripts/dump_rust_catalog.py, run once as the golden producer, outputs kept outside the repository):
- IntelliJ (`configs/intellij/intellij-h66b-budget.yml`, intellij-community at c6143439a2a4): 135404 items; the Rust builder gives JVM lane 129138/129138 equal in content, tokens and first-500 embed text (100%), generic lane 6266/6266 (100%); C/C++ lane has 0 items in this config. The earlier 93% was a stale reference (built from an old snapshot by rust_bench_prepare.py).
- Medium-repo vs the Python-built collection `code_diver_medium_gguf` (same commit as the golden catalog): `index` dry run reports added=82 (hidden .github files, decided by SPEC 5.1), changed=0, deleted=32556 (vendor points that the catalog excludes by design): every one of the 16450 reference items matches in content.
- Build of the IntelliJ catalog: 193 s in a debug build, 2.84 GB peak RSS (streaming output is still to do).
