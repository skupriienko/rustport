"""Property-based tests (Hypothesis) verifying Rust/Python parity."""
from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from rustport_ffi_architect import (
    estimate_ffi_breakeven,
    rank_python_hotspots,
    scaffold_safe_rust_worker,
)


@given(
    py_us=st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False),
    rs_us=st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False),
    ipc_us=st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False),
    calls=st.integers(min_value=1, max_value=20),
)
@settings(max_examples=40, deadline=None)
def test_property_breakeven_parity(py_us: float, rs_us: float, ipc_us: float, calls: int) -> None:
    r_res = estimate_ffi_breakeven(
        py_us, rs_us, ipc_overhead_us=ipc_us, calls_per_batch=calls, backend="rust"
    )
    p_res = estimate_ffi_breakeven(
        py_us, rs_us, ipc_overhead_us=ipc_us, calls_per_batch=calls, backend="python"
    )
    assert r_res == p_res
    assert r_res["profitable"] is (r_res["net_gain_us"] > 0.0)


@given(
    ops=st.lists(st.sampled_from(["parse", "score", "eval", "compute"]), min_size=0, max_size=4)
)
@settings(max_examples=20, deadline=None)
def test_property_scaffold_and_hotspot_parity(ops: list[str]) -> None:
    assert scaffold_safe_rust_worker("x_core", "x-worker", ops, backend="rust") == scaffold_safe_rust_worker(
        "x_core", "x-worker", ops, backend="python"
    )
    sources = [{"name": "a.py", "source": "for i in range(3):\n    pass\n"}]
    assert rank_python_hotspots(sources, backend="rust") == rank_python_hotspots(
        sources, backend="python"
    )
