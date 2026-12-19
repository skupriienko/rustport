"""Rust-first dispatch layer with exact pure-Python fallback parity."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any

from . import fallback
from .worker import call_worker, find_worker_binary


def using_rust_backend() -> bool:
    return find_worker_binary() is not None


def _dispatch(op: str, payload: dict[str, Any], backend: str) -> dict[str, Any] | None:
    if backend == "python":
        return None
    if backend in ("auto", "rust"):
        res = call_worker(op, payload)
        if res is not None:
            return res
        if backend == "rust":
            raise RuntimeError("Rust worker binary 'rustport-ffi-worker' is unavailable")
        return None
    raise ValueError(f"Unknown backend {backend!r}; expected 'auto', 'rust', or 'python'.")


def ping_raw(*, backend: str = "auto") -> dict[str, Any]:
    res = _dispatch("ping", {}, backend)
    return res if res is not None else fallback.ping()


def rank_python_hotspots_raw(
    sources: Sequence[Mapping[str, Any]],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    norm = [dict(s) for s in sources]
    res = _dispatch("rank_python_hotspots", {"sources": norm}, backend)
    return res if res is not None else fallback.rank_python_hotspots(norm)


def estimate_ffi_breakeven_raw(
    python_call_us: float,
    rust_call_us: float,
    *,
    ipc_overhead_us: float = 35.0,
    calls_per_batch: int = 1,
    backend: str = "auto",
) -> dict[str, Any]:
    res = _dispatch(
        "estimate_ffi_breakeven",
        {
            "python_call_us": python_call_us,
            "rust_call_us": rust_call_us,
            "ipc_overhead_us": ipc_overhead_us,
            "calls_per_batch": calls_per_batch,
        },
        backend,
    )
    return (
        res
        if res is not None
        else fallback.estimate_ffi_breakeven(
            python_call_us,
            rust_call_us,
            ipc_overhead_us=ipc_overhead_us,
            calls_per_batch=calls_per_batch,
        )
    )


def scaffold_safe_rust_worker_raw(
    crate_name: str = "safe_worker_core",
    bin_name: str = "safe-worker",
    ops: Sequence[str] = (),
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    norm_ops = [str(o) for o in ops]
    res = _dispatch(
        "scaffold_safe_rust_worker",
        {"crate_name": crate_name, "bin_name": bin_name, "ops": norm_ops},
        backend,
    )
    return (
        res
        if res is not None
        else fallback.scaffold_safe_rust_worker(
            crate_name=crate_name, bin_name=bin_name, ops=norm_ops
        )
    )


def benchmark_backends(iterations: int = 200) -> dict[str, Any]:
    iters = max(1, min(int(iterations), 5000))
    sources = [
        {
            "name": "hot.py",
            "source": "for i in range(10):\n    for j in range(10):\n        x = sum([i, j])\n",
        }
    ]

    t0 = time.perf_counter()
    for _ in range(iters):
        fallback.rank_python_hotspots(sources)
        fallback.estimate_ffi_breakeven(120.0, 5.0, ipc_overhead_us=35.0, calls_per_batch=1)
        fallback.scaffold_safe_rust_worker("demo_core", "demo-worker", ["parse"])
    py_us = ((time.perf_counter() - t0) / iters) * 1_000_000.0

    rust_avail = using_rust_backend()
    rust_us: float | None = None
    if rust_avail:
        r_iters = min(iters, 100)
        t1 = time.perf_counter()
        for _ in range(r_iters):
            rank_python_hotspots_raw(sources, backend="rust")
            estimate_ffi_breakeven_raw(
                120.0, 5.0, ipc_overhead_us=35.0, calls_per_batch=1, backend="rust"
            )
            scaffold_safe_rust_worker_raw("demo_core", "demo-worker", ["parse"], backend="rust")
        rust_us = ((time.perf_counter() - t1) / r_iters) * 1_000_000.0

    speedup = round(py_us / rust_us, 2) if (rust_us is not None and rust_us > 0) else None
    return {
        "ok": True,
        "iterations": iters,
        "rust_available": rust_avail,
        "rust_forbid_unsafe": True,
        "backend_active": "rust" if rust_avail else "python",
        "python_us_per_call": round(py_us, 2),
        "rust_us_per_call": round(rust_us, 2) if rust_us is not None else None,
        "speedup": speedup,
    }
