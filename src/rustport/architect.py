"""High-level Python-to-Rust hotspot ranking, breakeven, and scaffolding API."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .rust_core import (
    estimate_ffi_breakeven_raw,
    ping_raw,
    rank_python_hotspots_raw,
    scaffold_safe_rust_worker_raw,
    using_rust_backend,
)


def rank_python_hotspots(
    sources: Sequence[Mapping[str, Any]],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    """Rank Python source modules for Rust migration suitability."""
    return rank_python_hotspots_raw(sources, backend=backend)


def estimate_ffi_breakeven(
    python_call_us: float,
    rust_call_us: float,
    *,
    ipc_overhead_us: float = 35.0,
    calls_per_batch: int = 1,
    backend: str = "auto",
) -> dict[str, Any]:
    """Estimate FFI/IPC breakeven point to prevent net-negative Rust ports."""
    return estimate_ffi_breakeven_raw(
        python_call_us,
        rust_call_us,
        ipc_overhead_us=ipc_overhead_us,
        calls_per_batch=calls_per_batch,
        backend=backend,
    )


def scaffold_safe_rust_worker(
    crate_name: str = "safe_worker_core",
    bin_name: str = "safe-worker",
    ops: Sequence[str] = (),
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    """Generate deterministic #![forbid(unsafe_code)] Rust worker + Python fallback parity stubs."""
    return scaffold_safe_rust_worker_raw(
        crate_name=crate_name, bin_name=bin_name, ops=ops, backend=backend
    )


def audit_repo_for_rustport(
    repo_path: Path,
    *,
    max_files: int = 50,
    backend: str = "auto",
) -> dict[str, Any]:
    """Scan a local repository's Python files and rank migration hotspots."""
    root = Path(repo_path)
    sources: list[dict[str, str]] = []
    if root.is_dir():
        py_files = sorted(
            p
            for p in root.rglob("*.py")
            if ".git" not in p.parts and "target" not in p.parts and "__pycache__" not in p.parts
        )[: max(1, max_files)]
        for p in py_files:
            rel = str(p.relative_to(root))
            sources.append({"name": rel, "source": p.read_text(encoding="utf-8")})
    return rank_python_hotspots(sources, backend=backend)


def run_doctor() -> dict[str, Any]:
    """Verify Rust worker availability and Rust/Python parity."""
    rust_avail = using_rust_backend()
    sources = [
        {
            "name": "sample.py",
            "source": "for i in range(5):\n    for j in range(5):\n        pass\n",
        }
    ]
    py_res = rank_python_hotspots(sources, backend="python")
    parity_ok = True
    ping_info = ping_raw(backend="auto")
    if rust_avail:
        rs_res = rank_python_hotspots(sources, backend="rust")
        parity_ok = py_res == rs_res
    return {
        "ok": parity_ok,
        "rust_available": rust_avail,
        "forbid_unsafe": bool(ping_info.get("forbid_unsafe", True)),
        "parity_ok": parity_ok,
        "version": str(ping_info.get("version", "1.0.2")),
    }
