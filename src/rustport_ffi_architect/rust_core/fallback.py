"""Pure-Python fallback implementation with exact Rust parity for rustport-ffi-architect."""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

VERSION = "1.0.0"


def ping() -> dict[str, Any]:
    return {
        "pong": True,
        "forbid_unsafe": True,
        "version": VERSION,
    }


def _round_scale(x: float, scale: float) -> float:
    if not math.isfinite(x) or x == 0.0:
        return 0.0
    sign = -1.0 if x < 0.0 else 1.0
    val = math.floor(abs(x) * scale + 0.5) / scale
    out = sign * val
    return 0.0 if out == 0.0 else out


def _as_float(val: Any, default: float) -> float:
    if isinstance(val, bool) or val is None:
        return default
    if isinstance(val, (int, float)) and math.isfinite(float(val)):
        return float(val)
    return default


def _as_int(val: Any, default: int) -> int:
    if isinstance(val, bool) or val is None:
        return default
    if isinstance(val, int):
        return val
    if isinstance(val, float) and math.isfinite(val) and val.is_integer():
        return int(val)
    return default


def _count_occurrences(haystack: str, patterns: tuple[str, ...]) -> int:
    return sum(haystack.count(pat) for pat in patterns)


def _analyze_python_source(source: str) -> tuple[int, int, int, int, int, float, str]:
    loop_stack: list[int] = []
    loop_depth_max = 0
    nested_loop_count = 0

    for raw_line in source.splitlines():
        trimmed = raw_line.strip()
        if not trimmed or trimmed.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        while loop_stack and indent <= loop_stack[-1]:
            loop_stack.pop()
        if trimmed.startswith(("for ", "while ")):
            loop_stack.append(indent)
            depth = len(loop_stack)
            loop_depth_max = max(loop_depth_max, depth)
            if depth >= 2:
                nested_loop_count += 1

    numeric_byte_ops = _count_occurrences(
        source,
        (
            "bytearray",
            "bytes(",
            "struct.",
            "math.",
            "sum(",
            "range(",
            "float(",
            "int(",
            " << ",
            " >> ",
        ),
    )
    dynamic_hazards = _count_occurrences(
        source,
        (
            "eval(",
            "exec(",
            "getattr(",
            "setattr(",
            "globals(",
            "locals(",
            "isinstance(",
        ),
    )
    borrow_blockers = _count_occurrences(
        source,
        (
            "global ",
            "nonlocal ",
            "ctypes",
            "threading.Lock",
        ),
    )

    raw_score = (
        nested_loop_count * 25.0
        + numeric_byte_ops * 8.0
        - dynamic_hazards * 6.0
        - borrow_blockers * 10.0
    )
    clamped = max(0.0, min(100.0, raw_score))
    score = _round_scale(clamped, 100.0)
    if score >= 50.0:
        verdict = "port_now"
    elif score >= 20.0:
        verdict = "evaluate"
    else:
        verdict = "keep_python"

    return (
        loop_depth_max,
        nested_loop_count,
        numeric_byte_ops,
        dynamic_hazards,
        borrow_blockers,
        score,
        verdict,
    )


def rank_python_hotspots(sources: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    rows: list[tuple[float, str, int, int, int, int, int, str]] = []
    for item in sources:
        raw_name = item.get("name") if "name" in item else item.get("path", "")
        name = str(raw_name or "").strip()
        source = str(item.get("source") or "")
        max_d, nested, num_ops, dyn_h, blockers, score, verdict = _analyze_python_source(source)
        rows.append((score, name, max_d, nested, num_ops, dyn_h, blockers, verdict))

    rows.sort(key=lambda r: (-r[0], r[1]))
    top_candidate = rows[0][1] if rows else None
    hotspots = [
        {
            "name": name,
            "migration_score": score,
            "loop_depth_max": max_d,
            "nested_loop_count": nested,
            "numeric_byte_ops": num_ops,
            "dynamic_hazards": dyn_h,
            "borrow_blockers": blockers,
            "verdict": verdict,
        }
        for score, name, max_d, nested, num_ops, dyn_h, blockers, verdict in rows
    ]
    return {
        "ok": True,
        "file_count": len(hotspots),
        "top_candidate": top_candidate,
        "hotspots": hotspots,
    }


def estimate_ffi_breakeven(
    python_call_us: float,
    rust_call_us: float,
    ipc_overhead_us: float = 35.0,
    calls_per_batch: int = 1,
) -> dict[str, Any]:
    py_us = max(0.0, _as_float(python_call_us, 0.0))
    rs_us = max(0.0, _as_float(rust_call_us, 0.0))
    ipc_us = max(0.0, _as_float(ipc_overhead_us, 35.0))
    calls = max(1, _as_int(calls_per_batch, 1))

    py_total = py_us * float(calls)
    rust_total = ipc_us + rs_us * float(calls)
    net_gain = py_total - rust_total
    net_gain_rounded = _round_scale(net_gain, 10000.0)
    speedup = _round_scale(py_total / rust_total, 10000.0) if rust_total > 0.0 else 0.0
    breakeven_calls: int | None = None
    if py_us - rs_us > 1e-9:
        diff = py_us - rs_us
        ratio = math.floor(ipc_us / diff)
        breakeven_calls = 1_000_000_000 if ratio >= 1_000_000_000 else max(1, ratio + 1)

    profitable = net_gain_rounded > 0.0
    rec = "port_profitable" if profitable else "ipc_bound_keep_python"
    return {
        "ok": profitable,
        "profitable": profitable,
        "py_total_us": _round_scale(py_total, 10000.0),
        "rust_total_us": _round_scale(rust_total, 10000.0),
        "net_gain_us": net_gain_rounded,
        "speedup": speedup,
        "breakeven_calls": breakeven_calls,
        "recommendation": rec,
    }


def scaffold_safe_rust_worker(
    crate_name: str = "safe_worker_core",
    bin_name: str = "safe-worker",
    ops: Sequence[str] = (),
) -> dict[str, Any]:
    cname = str(crate_name or "safe_worker_core").strip()
    bname = str(bin_name or "safe-worker").strip()
    ops_set = {str(o).strip() for o in ops if str(o).strip()}
    if not ops_set:
        ops_set.add("compute")
    sorted_ops = sorted(ops_set)

    ok = bool(cname and bname)
    cargo_toml = (
        f'[package]\nname = "{cname}"\nversion = "1.0.0"\nedition = "2021"\n\n'
        f'[lib]\nname = "{cname}"\npath = "src/lib.rs"\n\n'
        f'[[bin]]\nname = "{bname}"\npath = "src/main.rs"\n\n[dependencies]\n'
    )
    main_rs = (
        "#![forbid(unsafe_code)]\n\n"
        f"use std::io::{{self, BufRead, Write}};\nuse {cname}::dispatch;\n\n"
        "fn main() -> io::Result<()> {\n"
        "    let mut out = io::BufWriter::new(io::stdout().lock());\n"
        "    for line in io::stdin().lock().lines() {\n"
        "        let raw = line?;\n"
        "        let resp = dispatch(raw.trim());\n"
        '        writeln!(out, "{resp}")?;\n'
        "        out.flush()?;\n"
        "    }\n"
        "    Ok(())\n}\n"
    )

    arms = ""
    py_fns = ""
    for op in sorted_ops:
        arms += f'        "{op}" => "{{\\"ok\\":true,\\"op\\":\\"{op}\\"}}".to_string(),\n'
        py_fns += (
            f"def {op}(payload: dict[str, object]) -> dict[str, object]:\n"
            f'    return {{"ok": True, "op": "{op}", "payload": dict(payload)}}\n\n'
        )

    lib_rs = (
        "#![forbid(unsafe_code)]\n\n"
        "pub fn dispatch(op: &str) -> String {\n"
        "    match op {\n"
        f"{arms}"
        '        _ => "{\\"ok\\":false}".to_string(),\n'
        "    }\n}\n"
    )
    fallback_py = (
        '"""Pure-Python fallback parity module."""\nfrom __future__ import annotations\n\n'
        f"{py_fns}"
    )

    return {
        "ok": ok,
        "crate_name": cname,
        "bin_name": bname,
        "ops": sorted_ops,
        "cargo_toml": cargo_toml,
        "main_rs": main_rs,
        "lib_rs": lib_rs,
        "fallback_py": fallback_py,
    }
