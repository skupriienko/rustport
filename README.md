# rustport-ffi-architect

Zero-dependency Python-to-Rust migration hotspot ranker, JSON/IPC FFI breakeven estimator, and `#![forbid(unsafe_code)]` Rust worker scaffolder with a Pure Safe Rust worker core, 9-command CLI, and 8-tool MCP server (`protocolVersion 2026-07-28`).

## Features

1. **`rank_python_hotspots`**: Scores nested loops, numeric/byte crunching, dynamic-typing hazards, and borrow-checker ownership blockers for Rust migration.
2. **`estimate_ffi_breakeven`**: Models JSON/IPC boundary latency against algorithmic speedup to prevent net-negative Rust ports.
3. **`scaffold_safe_rust_worker`**: Generates deterministic `#![forbid(unsafe_code)]` Rust `Cargo.toml`, `main.rs`, `lib.rs`, and Python `fallback.py` parity skeletons.

## CLI (9 Subcommands)

```bash
rustport-ffi-architect rank-hotspots sources.json
rustport-ffi-architect breakeven --python-us 120 --rust-us 5 --ipc-us 35 --calls 1
rustport-ffi-architect scaffold --crate-name demo_core --bin-name demo-worker --ops parse score
rustport-ffi-architect audit-repo .
rustport-ffi-architect doctor
rustport-ffi-architect ping
rustport-ffi-architect verify-license
rustport-ffi-architect benchmark --iterations 200
rustport-ffi-architect mcp
```

## MCP Server (8 Tools)

Protocol version `2026-07-28`, stdio JSON-RPC 2.0 with a 4 MiB per-line stdin guard:
- `rustport_rank_hotspots`
- `rustport_estimate_breakeven`
- `rustport_scaffold_worker`
- `rustport_audit_repo`
- `rustport_doctor`
- `rustport_ping`
- `rustport_verify_license`
- `rustport_benchmark`

## License

Dual-contour Open-Core: Apache License 2.0 ([LICENSE](LICENSE)) for the core + Common Paper Commercial License ([LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md)) at `$119.00/mo` for enterprise/fleet usage. See [NOTICE](NOTICE).
