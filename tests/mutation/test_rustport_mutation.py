"""Mutation-sensitivity tests for rustport."""

from __future__ import annotations

from rustport import estimate_ffi_breakeven, rank_python_hotspots


def test_mutation_ipc_bound_flips_recommendation() -> None:
    profitable = estimate_ffi_breakeven(100.0, 5.0, ipc_overhead_us=35.0, calls_per_batch=1)
    assert profitable["profitable"] is True

    # Mutate: tiny python_call_us below IPC overhead -> ipc_bound_keep_python
    ipc_bound = estimate_ffi_breakeven(10.0, 5.0, ipc_overhead_us=35.0, calls_per_batch=1)
    assert ipc_bound["profitable"] is False
    assert ipc_bound["recommendation"] == "ipc_bound_keep_python"


def test_mutation_dynamic_hazard_reduces_score() -> None:
    clean = [
        {
            "name": "m.py",
            "source": "for i in range(10):\n    for j in range(10):\n        x = sum([i, j])\n",
        }
    ]
    haz = [
        {
            "name": "m.py",
            "source": "for i in range(10):\n    for j in range(10):\n        x = eval('i+j')\n        global g\n",
        }
    ]
    s_clean = rank_python_hotspots(clean)["hotspots"][0]["migration_score"]
    s_haz = rank_python_hotspots(haz)["hotspots"][0]["migration_score"]
    assert s_clean > s_haz
