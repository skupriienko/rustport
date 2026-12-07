# rustport-ffi-architect

[![CI](https://github.com/skupriienko/rustport-ffi-architect/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/rustport-ffi-architect/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg) ![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg) ![Rust Core](https://img.shields.io/badge/rust-pure%20safe%20core-orange.svg)

Zero-dependency Python-to-Rust hotspot ranker, JSON/IPC FFI breakeven estimator, and `#![forbid(unsafe_code)]` Rust worker scaffolder.

## Why It Exists & Architecture

Porting Python workloads to Rust blindly often wastes engineering time on cold FFI boundaries or I/O-bound functions. `rustport-ffi-architect` statically analyzes Python ASTs to rank CPU hotspots, models serialization and IPC breakeven thresholds, and scaffolds leak-free `#![forbid(unsafe_code)]` Rust stdio workers with exact Python fallback parity.

### Module Layout

- `architect.py` — High-level hotspot ranking, FFI breakeven estimation, repo auditing, and worker scaffolding.
- `rust_core/` — Rust-first dispatch layer with line-delimited JSON stdio worker client (`worker.py`) and pure-Python fallback (`fallback.py`).
- `cli.py` & `mcp_server.py` — 9-subcommand CLI and zero-dependency JSON-RPC 2.0 MCP server.
- `license_guard.py` — Offline/online HMAC-SHA256 commercial license verification.

## Installation

```bash
pip install "git+https://github.com/skupriienko/rustport-ffi-architect.git"
```

Optional Pure Safe Rust worker build (falls back to exact-parity pure Python automatically if not built):

```bash
cargo build --manifest-path rust/Cargo.toml --release
```

## Quickstart

### CLI

```bash
rustport-ffi-architect doctor
rustport-ffi-architect rank-hotspots --input src/app.py
rustport-ffi-architect breakeven --payload-bytes 4096 --python-ms 12.5 --rust-ms 0.8
```

Available CLI subcommands: `rank-hotspots`, `breakeven`, `scaffold`, `audit-repo`, `doctor`, `ping`, `verify-license`, `benchmark`, `mcp`.

### Python API

```python
from rustport_ffi_architect.architect import rank_python_hotspots, estimate_ffi_breakeven

hotspots = rank_python_hotspots("def heavy(n):\n    return sum(i * i for i in range(n))\n")
breakeven = estimate_ffi_breakeven(payload_bytes=4096, python_ms=12.5, rust_ms=0.8)
print(hotspots, breakeven)
```

### MCP Server (Stdio JSON-RPC 2.0)

```json
{
  "mcpServers": {
    "rustport-ffi-architect": {
      "command": "rustport-ffi-architect-mcp",
      "args": []
    }
  }
}
```

Exposed MCP tools: `rustport_rank_hotspots`, `rustport_estimate_breakeven`, `rustport_scaffold_worker`, `rustport_audit_repo`, `rustport_doctor`, `rustport_ping`, `rustport_verify_license`, `rustport_benchmark`.

All MCP tools communicate over newline-delimited JSON-RPC 2.0 on `stdio` with deterministic outputs and zero external network calls.

## Development & Verification

```bash
pytest -q
cargo test --manifest-path rust/Cargo.toml -q
```

See [SECURITY.md](SECURITY.md) for vulnerability reporting.

## License

Dual-licensed under **Apache-2.0** for open-source and **Community Seed** usage (`< 200` employees and `< $10M` annual revenue), and a commercial license for larger organizations. See [LICENSE](LICENSE) and [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md) for details.
