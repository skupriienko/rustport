"""Zero-dependency Stdio JSON-RPC 2.0 MCP Server (protocolVersion 2026-07-28) for rustport."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO

from .architect import (
    audit_repo_for_rustport,
    estimate_ffi_breakeven,
    rank_python_hotspots,
    run_doctor,
    scaffold_safe_rust_worker,
)
from .license_guard import verify_license_token
from .rust_core import benchmark_backends, ping_raw

SERVER_NAME = "rustport-mcp"
SERVER_VERSION = "1.0.2"
PROTOCOL_VERSION = "2026-07-28"
MAX_STDIN_LINE_BYTES = 4_194_304

TOOLS: list[dict[str, Any]] = [
    {
        "name": "rustport_rank_hotspots",
        "description": "Rank Python source modules for Rust migration suitability.",
        "inputSchema": {
            "type": "object",
            "required": ["sources"],
            "properties": {"sources": {"type": "array"}, "backend": {"type": "string"}},
        },
    },
    {
        "name": "rustport_estimate_breakeven",
        "description": "Estimate JSON/IPC FFI breakeven point vs algorithmic speedup.",
        "inputSchema": {
            "type": "object",
            "required": ["python_call_us", "rust_call_us"],
            "properties": {
                "python_call_us": {"type": "number"},
                "rust_call_us": {"type": "number"},
                "ipc_overhead_us": {"type": "number"},
                "calls_per_batch": {"type": "integer"},
                "backend": {"type": "string"},
            },
        },
    },
    {
        "name": "rustport_scaffold_worker",
        "description": "Generate deterministic #![forbid(unsafe_code)] Rust worker + Python fallback parity stubs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "crate_name": {"type": "string"},
                "bin_name": {"type": "string"},
                "ops": {"type": "array"},
                "backend": {"type": "string"},
            },
        },
    },
    {
        "name": "rustport_audit_repo",
        "description": "Scan a local repository for Python-to-Rust migration hotspots.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "max_files": {"type": "integer"},
                "backend": {"type": "string"},
            },
        },
    },
    {
        "name": "rustport_doctor",
        "description": "Verify Pure Safe Rust worker availability and Rust/Python parity.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "rustport_ping",
        "description": "Ping the active Rust or Python backend.",
        "inputSchema": {"type": "object", "properties": {"backend": {"type": "string"}}},
    },
    {
        "name": "rustport_verify_license",
        "description": "Verify Community Seed or commercial license token.",
        "inputSchema": {"type": "object", "properties": {"token": {"type": "string"}}},
    },
    {
        "name": "rustport_benchmark",
        "description": "Benchmark Python fallback vs Pure Safe Rust worker.",
        "inputSchema": {"type": "object", "properties": {"iterations": {"type": "integer"}}},
    },
]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    backend = str(args.get("backend", "auto"))
    if name == "rustport_rank_hotspots":
        return rank_python_hotspots(args["sources"], backend=backend)
    if name == "rustport_estimate_breakeven":
        return estimate_ffi_breakeven(
            float(args["python_call_us"]),
            float(args["rust_call_us"]),
            ipc_overhead_us=float(args.get("ipc_overhead_us", 35.0)),
            calls_per_batch=int(args.get("calls_per_batch", 1)),
            backend=backend,
        )
    if name == "rustport_scaffold_worker":
        return scaffold_safe_rust_worker(
            crate_name=str(args.get("crate_name", "safe_worker_core")),
            bin_name=str(args.get("bin_name", "safe-worker")),
            ops=args.get("ops") or (),
            backend=backend,
        )
    if name == "rustport_audit_repo":
        return audit_repo_for_rustport(
            Path(str(args.get("path", "."))),
            max_files=int(args.get("max_files", 50)),
            backend=backend,
        )
    if name == "rustport_doctor":
        return run_doctor()
    if name == "rustport_ping":
        return ping_raw(backend=backend)
    if name == "rustport_verify_license":
        return verify_license_token(args.get("token"))
    if name == "rustport_benchmark":
        return benchmark_backends(int(args.get("iterations", 200)))
    raise KeyError(f"Unknown tool {name!r}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params") or {}
        try:
            payload = _call_tool(str(params.get("name", "")), dict(params.get("arguments") or {}))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload)}],
                    "isError": False,
                },
            }
        except (KeyError, TypeError, ValueError, OSError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_stdio_server(stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    for line in in_stream:
        if len(line.encode("utf-8")) > MAX_STDIN_LINE_BYTES:
            resp: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Request line exceeds 4 MiB guard"},
            }
        else:
            raw = line.strip()
            if not raw:
                continue
            try:
                req = json.loads(raw)
                resp = handle_rpc_request(req)
            except json.JSONDecodeError as exc:
                resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": str(exc)},
                }
        if resp is not None:
            out_stream.write(json.dumps(resp) + "\n")
            out_stream.flush()


def main() -> None:
    run_stdio_server()


if __name__ == "__main__":
    main()
