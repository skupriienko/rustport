"""Command-line interface for rustport (9 subcommands)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .architect import (
    audit_repo_for_rustport,
    estimate_ffi_breakeven,
    rank_python_hotspots,
    run_doctor,
    scaffold_safe_rust_worker,
)
from .license_guard import verify_license_token
from .rust_core import benchmark_backends, ping_raw


def _read_json_input(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _emit(data: Any) -> None:
    print(json.dumps(data, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rustport",
        description="Python-to-Rust hotspot ranker, FFI breakeven estimator, and #![forbid(unsafe_code)] worker scaffolder.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_rank = sub.add_parser("rank-hotspots", help="Rank Python source hotspots from JSON")
    p_rank.add_argument("input_json", type=Path)
    p_rank.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    p_be = sub.add_parser("breakeven", help="Estimate JSON/IPC FFI breakeven point")
    p_be.add_argument("--python-us", type=float, required=True)
    p_be.add_argument("--rust-us", type=float, required=True)
    p_be.add_argument("--ipc-us", type=float, default=35.0)
    p_be.add_argument("--calls", type=int, default=1)
    p_be.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    p_sc = sub.add_parser(
        "scaffold", help="Scaffold a #![forbid(unsafe_code)] Rust worker + Python fallback"
    )
    p_sc.add_argument("--crate-name", default="safe_worker_core")
    p_sc.add_argument("--bin-name", default="safe-worker")
    p_sc.add_argument("--ops", nargs="*", default=["compute"])
    p_sc.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    p_aud = sub.add_parser(
        "audit-repo", help="Scan a local Python repository for Rust migration hotspots"
    )
    p_aud.add_argument("path", type=Path, default=Path("."), nargs="?")
    p_aud.add_argument("--max-files", type=int, default=50)
    p_aud.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    sub.add_parser("doctor", help="Check Rust worker availability and Rust/Python parity")

    p_ping = sub.add_parser("ping", help="Ping the active backend")
    p_ping.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    p_lic = sub.add_parser(
        "verify-license", help="Verify Community Seed or commercial license token"
    )
    p_lic.add_argument("--token", default=None)

    p_bench = sub.add_parser("benchmark", help="Benchmark Python fallback vs Pure Safe Rust worker")
    p_bench.add_argument("--iterations", type=int, default=200)

    sub.add_parser("mcp", help="Run stdio JSON-RPC 2.0 MCP server (2026-07-28)")

    args = parser.parse_args(argv)

    if args.command == "rank-hotspots":
        payload = _read_json_input(args.input_json)
        sources = payload.get("sources", []) if isinstance(payload, dict) else payload
        _emit(rank_python_hotspots(sources, backend=args.backend))
        return 0
    if args.command == "breakeven":
        _emit(
            estimate_ffi_breakeven(
                args.python_us,
                args.rust_us,
                ipc_overhead_us=args.ipc_us,
                calls_per_batch=args.calls,
                backend=args.backend,
            )
        )
        return 0
    if args.command == "scaffold":
        _emit(
            scaffold_safe_rust_worker(
                crate_name=args.crate_name,
                bin_name=args.bin_name,
                ops=args.ops,
                backend=args.backend,
            )
        )
        return 0
    if args.command == "audit-repo":
        _emit(audit_repo_for_rustport(args.path, max_files=args.max_files, backend=args.backend))
        return 0
    if args.command == "doctor":
        _emit(run_doctor())
        return 0
    if args.command == "ping":
        _emit(ping_raw(backend=args.backend))
        return 0
    if args.command == "verify-license":
        _emit(verify_license_token(args.token))
        return 0
    if args.command == "benchmark":
        _emit(benchmark_backends(args.iterations))
        return 0
    if args.command == "mcp":
        from .mcp_server import run_stdio_server

        run_stdio_server()
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
