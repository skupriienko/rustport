# Architecture — `rustport`

**`rustport`** (`v1.0.2`, `Apache-2.0`, `requires-python = ">=3.10"`, `dependencies = []`) stops teams from porting I/O-bound or FFI-choked Python functions to Rust. It ranks **AST CPU hotspots**, computes **JSON/IPC breakeven thresholds**, and scaffolds **`#![forbid(unsafe_code)]` Rust stdio workers** with exact pure-Python fallback parity.

## Dual-Plane System Topology

```text
+------------------------------------------------------------------------------+
|                       Client & CI/CD Entrypoints                             |
|   CLI: rustport | rustport-ffi-architect (rustport.cli:main)                 |
|   MCP: rustport-mcp | rustport-ffi-architect-mcp (rustport.mcp_server:main)  |
+--------------------------------------+---------------------------------------+
                                       |
                                       v
+------------------------------------------------------------------------------+
|                   Python Control Plane (src/rustport/)                       |
|   architect.py     — hotspot ranking, breakeven math, repo audit, scaffold   |
|   rust_core/       — dispatch to `rustport-ffi-worker --worker` / fallback   |
|   license_guard.py — offline/online HMAC-SHA256 commercial license check     |
+--------------------+----------------------------------+----------------------+
                     |                                  |
                     v                                  v
+------------------------------------+  +--------------------------------------+
|   Pure Safe Rust Core (rust/)      |  |   Generated Worker Scaffold Output   |
|   rustport_ffi_core / worker       |  |   #![forbid(unsafe_code)] Cargo proj |
|   #![forbid(unsafe_code)]          |  |   Line-delimited JSON stdio IPC      |
|   Zero external Rust crates        |  |   1:1 pure-Python fallback module    |
+--------------------+---------------+  +------------------+-------------------+
                     |                                     |
                     +------------------+------------------+
                                        v
+------------------------------------------------------------------------------+
|                  Breakeven Verdict & Hotspot Ranking Report                  |
|   Prevents negative-ROI rewrites of I/O-bound or IPC-dominated functions     |
+------------------------------------------------------------------------------+
```

## Core Subsystems

### 1. AST CPU Hotspot Ranker (`rank_python_hotspots`)
- Scores Python source ASTs statically for CPU density (loops, arithmetic, allocations) while penalizing dynamic `eval`/`exec` and I/O-bound code paths.
- Surfaces the top porting candidate before investing engineering time in Rust rewrites.

### 2. JSON/IPC Breakeven Model (`estimate_ffi_breakeven`)
- Models `python_call_us`, `rust_call_us`, `ipc_overhead_us`, and `calls_per_batch` to determine the exact batch threshold where Rust beats pure Python after serialization and boundary-crossing overhead.

### 3. Safe Rust Worker Scaffolder (`scaffold_safe_rust_worker`)
- Generates a zero-dependency `#![forbid(unsafe_code)]` Rust stdio worker paired with a deterministic pure-Python fallback module (`fallback.py`).

### 4. Dual CLI & Stdio MCP Entrypoints
- CLI aliases: `rustport`, `rustport-ffi-architect` (`rustport.cli:main`).
- MCP aliases: `rustport-mcp`, `rustport-ffi-architect-mcp` (`rustport.mcp_server:main`).
- Ships with `dependencies = []` (`requires-python = ">=3.10"`) and `py.typed`.

## Key Source Modules & Symbols

| Module / Path | Primary Responsibility | Key Symbols / Contracts |
| :--- | :--- | :--- |
| `src/rustport/architect.py` | High-level ranking, breakeven & scaffolding | `rank_python_hotspots`, `estimate_ffi_breakeven`, `audit_repo_for_rustport`, `run_doctor`, `scaffold_safe_rust_worker` |
| `src/rustport/rust_core/` | Dual-engine dispatch & fallback | `rustport-ffi-worker --worker`, `fallback.py` |
| `src/rustport/cli.py` | 9-subcommand CLI | `rustport.cli:main` (`rustport`, `rustport-ffi-architect`) |
| `src/rustport/mcp_server.py` | 8-tool Stdio MCP server | `rustport.mcp_server:main` (`rustport-mcp`, `rustport-ffi-architect-mcp`) |
| `src/rustport/license_guard.py` | Commercial license verification | Offline/online HMAC-SHA256 |
| `rust/` | Zero-crate Pure Safe Rust core | `rustport_ffi_core`, `rustport-ffi-worker`, `#![forbid(unsafe_code)]` |

## AIAG-VDA FMEA Failure Mode Matrix

| Failure Mode | Potential Effect | Severity | Occurrence | Detection | Mitigation |
| :--- | :--- | :---: | :---: | :---: | :--- |
| Porting I/O-bound function to Rust | Zero speedup, wasted engineering effort | High | High | High | Static AST CPU-density ranking |
| Unbatched small calls across JSON/IPC | Rust slower than pure Python | High | High | High | Explicit `estimate_ffi_breakeven` batch math |
| Zero-copy PyO3/Arrow workload modeled as JSON | Skewed breakeven estimate | Medium | Medium | Medium | Documented in `README.md` `When NOT to Use` |
| Missing compiled `rustport-ffi-worker` | Broken local/CI invocation | Low | Medium | High | Automatic pure-Python fallback (`fallback.py`) |
| Divergent Rust vs Python verdicts | Parity regression | High | Low | High | `hypothesis` + unit test parity verification |
| Unsafe FFI block introduced in scaffold | Memory-safety hazard | High | Low | High | Scaffold enforces `#![forbid(unsafe_code)]` |
| Runtime call-count blind spot | Static AST misses hot dynamic paths | Medium | Medium | Medium | Pair with `py-spy`, `Scalene`, or `Austin` |
| Warning regressions in tests | Silent Python deprecation break | Low | Low | High | `pytest` with `addopts = "-W error"` |

## Verification & Quality Gates

- **Tests:** `pytest` (`testpaths = ["tests"]`, `addopts = "-W error"`, `pythonpath = ["src"]`, `hypothesis>=6.100.0`).
- **Static Checks:** `ruff` (`line-length = 100`, `target-version = "py310"`), `mypy` (`python_version = "3.10"`, `warn_return_any = true`).
- **Rust Tests:** `cargo test --manifest-path rust/Cargo.toml -q`.
- **License Files:** `LICENSE`, `NOTICE`, `LICENSE-COMMERCIAL.md` (`Apache-2.0` + Community Seed).

## Operational & Scope Boundaries

- `rustport` is a **pre-porting decision, breakeven, and scaffolding tool** for line-delimited JSON/IPC `#![forbid(unsafe_code)]` Rust workers.
- It does **not** perform live runtime CPU sampling (pair with `py-spy`/`Scalene`/`Austin`) or build in-process PyO3/Arrow extensions (use `maturin`/`PyO3`).

## Appendix: Package Metadata

- **Version:** `1.0.2` (`Development Status :: 4 - Beta`).
- **Python Support:** `3.10`, `3.11`, `3.12`, `3.13` (`dependencies = []`).
- **Homepage:** `https://github.com/skupriienko/rustport`.
- **Interactive Lab:** `https://skupriienko.github.io/rustport/`.
- **Issue Tracker:** `https://github.com/skupriienko/rustport/issues`.
- **Build Backend:** `setuptools>=75.0.0`.
- **Typing Marker:** `rustport = ["py.typed"]`.
- **CLI Subcommands:** `rank-hotspots`, `breakeven`, `scaffold`, `audit-repo`, `doctor`, `ping`, `verify-license`, `benchmark`, `mcp`.
- **MCP Protocol:** Stdio JSON-RPC 2.0 (`2026-07-28`, 4 MiB line limit).
- **Zero Runtime Deps:** Pure Python stdlib + optional Pure Safe Rust worker.
- **Maintainer:** Serhii Kupriienko (`@skupriienko`).
- **Documentation Sync:** Keep `README.md` matrix aligned with `docs/COMPETITIVE_RESEARCH.md`.
- **Review Cadence:** Re-check `PyO3`/`maturin`, `mypyc`, and `Numba` benchmarks periodically.
- **Safety Invariant:** Generated workers carry `#![forbid(unsafe_code)]`.
- **Parity Guarantee:** Automatic exact-parity pure-Python fallback.
- **License Posture:** Dual-licensed `Apache-2.0` + Community Seed.
- **CI Discipline:** Strict `-W error` prevents silent warnings.
- **Next Milestone:** Add optional profiling import hooks for `py-spy` folded stacks.
