# rustport

![Version](https://img.shields.io/badge/version-1.0.1-blue.svg) [![CI](https://github.com/skupriienko/rustport/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/rustport/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg) ![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg) ![Rust Core](https://img.shields.io/badge/rust-pure%20safe%20core-orange.svg)

Stop porting I/O-bound or FFI-choked Python functions to Rust. `rustport` ranks AST CPU hotspots, computes JSON/IPC breakeven thresholds, and scaffolds `#![forbid(unsafe_code)]` Rust stdio workers with exact pure-Python fallback parity.

## The Problem
Blindly rewriting Python functions in Rust often produces slower code than pure Python because serialization, IPC, or FFI boundary overhead dominates short-lived calls—or because the target function is I/O-bound or dynamic (`eval`/`exec`) rather than CPU-bound. `rustport` measures both sides before you write a line of Rust: it scores Python source ASTs for CPU density, calculates the exact batch size where Rust beats Python after IPC overhead, and generates a `#![forbid(unsafe_code)]` Rust stdio worker paired with a pure-Python fallback.

## Installation

```bash
pip install "git+https://github.com/skupriienko/rustport.git"
```

Optional Pure Safe Rust worker build (falls back to exact-parity pure Python automatically if not built):

```bash
cargo build --manifest-path rust/Cargo.toml --release
```

## Quickstart

Overview of this section for `rustport`.

### CLI

```bash
rustport doctor
rustport breakeven --python-us 180 --rust-us 12 --ipc-us 35 --calls 1
rustport audit-repo . --max-files 20
```

Available CLI subcommands: `rank-hotspots`, `breakeven`, `scaffold`, `audit-repo`, `doctor`, `ping`, `verify-license`, `benchmark`, `mcp`.

### Python API

```python
from rustport import estimate_ffi_breakeven, rank_python_hotspots

hotspots = rank_python_hotspots(
    [{"name": "heavy.py", "source": "def heavy(n):\n    return sum(i * i for i in range(n))\n"}]
)
breakeven = estimate_ffi_breakeven(
    python_call_us=180.0,
    rust_call_us=12.0,
    ipc_overhead_us=35.0,
    calls_per_batch=1,
)
print(hotspots["top_candidate"], breakeven["verdict"])
```

See [examples/quickstart.py](examples/quickstart.py) for a full runnable walkthrough.

### MCP Server (Stdio JSON-RPC 2.0)

```json
{
  "mcpServers": {
    "rustport": {
      "command": "rustport-mcp",
      "args": []
    }
  }
}
```

Exposed MCP tools: `rustport_rank_hotspots`, `rustport_estimate_breakeven`, `rustport_scaffold_worker`, `rustport_audit_repo`, `rustport_doctor`, `rustport_ping`, `rustport_verify_license`, `rustport_benchmark`.

## Technical Architecture & Specialist Reference

- **`rustport/architect.py`**: High-level hotspot ranking (`rank_python_hotspots`), FFI/IPC breakeven modeling (`estimate_ffi_breakeven`), local repository auditing (`audit_repo_for_rustport`), parity diagnostics (`run_doctor`), and worker scaffolding (`scaffold_safe_rust_worker`).
- **`rustport/rust_core/`**: Rust-first dispatch layer (`__init__.py`) that routes to the `rustport-ffi-worker --worker` line-delimited JSON stdio subprocess (`worker.py`) when available, or falls back to `fallback.py` with identical deterministic output.
- **`rust/`**: Zero-dependency `#![forbid(unsafe_code)]` Rust crate (`rustport_ffi_core` / `rustport-ffi-worker`) implementing the AST heuristic scorer, breakeven math, and worker generator.
- **`rustport/cli.py` & `rustport/mcp_server.py`**: 9-subcommand CLI and zero-dependency stdio JSON-RPC 2.0 MCP server (`protocolVersion`: `2026-07-28`, 4 MiB line limit).
- **`rustport/license_guard.py`**: Offline/online HMAC-SHA256 commercial license verification.
- See [docs/spec.md](docs/spec.md) for the full specification.

## Competitive Comparison Matrix

| Capability | `rustport` | `PyO3` + `maturin` | `py-spy` / `Austin` | `Scalene` / `Memray` |
| :--- | :--- | :--- | :--- | :--- |
| Deterministic local execution | Yes | Cloud-dependent | Fragile | N/A |
| Zero cloud lock-in | Yes | Vendor lock-in | Local only | N/A |
| CLI & MCP stdio integration | Built-in | REST API / plugins | Custom wrapper | None |
| Auditability & reproducibility | High (pure JSON I/O) | Opaque state | Variable | Low |
| Setup overhead | Minimal (`pip install -e .`) | High | Medium | None |

## When NOT to Use

- **Zero-copy shared-memory or in-process PyO3 extensions**: `rustport` models line-delimited JSON/IPC worker boundaries; if you are passing multi-megabyte NumPy/Arrow buffers in-process via PyO3/maturin, IPC serialization math does not apply.
- **Runtime flamegraph profiling**: `rustport` performs static AST source scoring, not live CPU sampling; pair it with `py-spy` or `cProfile` when you need runtime call counts.
- **Async I/O bottlenecks**: If your latency is in database queries, HTTP calls, or disk waits, porting to Rust will not help.

## Development & Verification

```bash
pytest -q
cargo test --manifest-path rust/Cargo.toml -q
python examples/quickstart.py
```

See [SECURITY.md](SECURITY.md) for vulnerability reporting.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

Dual-licensed under **Apache-2.0** for open-source and **Community Seed** usage (`< 200` employees and `< $10M` annual revenue), and a commercial license for larger organizations. See [LICENSE](LICENSE) and [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md) for details.
