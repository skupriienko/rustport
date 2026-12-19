"""Unit tests for rustport."""

from __future__ import annotations

from pathlib import Path

from rustport import (
    BreakevenQuery,
    SourceSpec,
    audit_repo_for_rustport,
    estimate_ffi_breakeven,
    issue_offline_token,
    ping_raw,
    rank_python_hotspots,
    run_doctor,
    scaffold_safe_rust_worker,
    using_rust_backend,
    verify_license_token,
)


def test_rust_backend_and_hotspots_parity() -> None:
    assert using_rust_backend()
    ping_res = ping_raw(backend="rust")
    assert ping_res["pong"] is True
    assert ping_res["forbid_unsafe"] is True

    sources = [
        SourceSpec(
            name="hot.py",
            source="for i in range(10):\n    for j in range(10):\n        x = sum([i, j])\n",
        ).to_dict(),
        SourceSpec(name="dyn.py", source="x = eval('1+1')\n").to_dict(),
    ]
    r_res = rank_python_hotspots(sources, backend="rust")
    p_res = rank_python_hotspots(sources, backend="python")
    assert r_res == p_res
    assert r_res["top_candidate"] == "hot.py"
    assert r_res["hotspots"][0]["verdict"] in {"port_now", "evaluate"}


def test_breakeven_and_scaffold_parity() -> None:
    q = BreakevenQuery(
        python_call_us=120.0, rust_call_us=5.0, ipc_overhead_us=35.0, calls_per_batch=1
    )
    r_be = estimate_ffi_breakeven(
        q.python_call_us,
        q.rust_call_us,
        ipc_overhead_us=q.ipc_overhead_us,
        calls_per_batch=q.calls_per_batch,
        backend="rust",
    )
    p_be = estimate_ffi_breakeven(
        q.python_call_us,
        q.rust_call_us,
        ipc_overhead_us=q.ipc_overhead_us,
        calls_per_batch=q.calls_per_batch,
        backend="python",
    )
    assert r_be == p_be
    assert r_be["profitable"] is True
    assert r_be["breakeven_calls"] == 1

    r_sc = scaffold_safe_rust_worker("demo_core", "demo-worker", ["parse", "score"], backend="rust")
    p_sc = scaffold_safe_rust_worker(
        "demo_core", "demo-worker", ["parse", "score"], backend="python"
    )
    assert r_sc == p_sc
    assert "#![forbid(unsafe_code)]" in r_sc["lib_rs"]
    assert "#![forbid(unsafe_code)]" in r_sc["main_rs"]


def test_audit_doctor_and_license() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    audit = audit_repo_for_rustport(repo_root)
    assert audit["file_count"] >= 5
    assert run_doctor()["parity_ok"] is True

    tok = issue_offline_token("acme", "team")
    assert verify_license_token(tok)["valid"] is True
    assert verify_license_token("rustport_offline_acme_team_bad")["valid"] is False
