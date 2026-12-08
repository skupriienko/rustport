# rustport Specification

## Purpose

`rustport` prevents engineering teams from wasting sprints porting I/O-bound or FFI-choked Python functions to Rust. It provides deterministic AST-based hotspot ranking, JSON/IPC FFI breakeven modeling, and leak-free `#![forbid(unsafe_code)]` Rust stdio worker scaffolding with exact pure-Python fallback parity.

## Architecture

1. **Public Python API (`rustport.architect`)**
   - `rank_python_hotspots(sources, backend="auto")`: Ranks Python modules by loop/math density vs. dynamic/I/O penalties.
   - `estimate_ffi_breakeven(python_call_us, rust_call_us, ipc_overhead_us=35.0, calls_per_batch=1, backend="auto")`: Calculates net speedup, breakeven batch size, and migration verdict.
   - `scaffold_safe_rust_worker(crate_name, bin_name, ops, backend="auto")`: Generates `Cargo.toml`, `src/lib.rs`, `src/main.rs`, and a matching Python fallback module.
   - `audit_repo_for_rustport(repo_path, max_files=50, backend="auto")`: Scans `.py` files in a local directory and ranks migration candidates.
   - `run_doctor()`: Checks Rust worker binary availability and verifies Rust/Python output parity.

2. **Rust-First Dispatch (`rustport.rust_core`)**
   - `worker.py`: Locates `rustport-ffi-worker` in the package directory, `rust/target/release`, `rust/target/debug`, or `PATH`, and communicates over newline-delimited JSON stdio (`--worker`).
   - `fallback.py`: Pure-Python implementation with exact output parity when the Rust binary is absent or `RUSTPORT_DISABLE_RUST=1` is set.

3. **Pure Safe Rust Core (`rust/`)**
   - `#![forbid(unsafe_code)]` enforced at crate root (`src/lib.rs` and `src/main.rs`).
   - Zero external crate dependencies.

4. **CLI (`rustport`) & MCP Server (`rustport-mcp`)**
   - 9 CLI subcommands: `rank-hotspots`, `breakeven`, `scaffold`, `audit-repo`, `doctor`, `ping`, `verify-license`, `benchmark`, `mcp`.
   - Stdio JSON-RPC 2.0 MCP server (`protocolVersion`: `2026-07-28`) with 4 MiB line guard.
