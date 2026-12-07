"""Fuzz-style adversarial input tests for rustport-ffi-architect."""
from __future__ import annotations

import io
import json
import random

from rustport_ffi_architect import estimate_ffi_breakeven, rank_python_hotspots
from rustport_ffi_architect.mcp_server import MAX_STDIN_LINE_BYTES, run_stdio_server


def test_fuzz_random_sources_and_breakeven() -> None:
    rng = random.Random(20260730)
    snippets = [
        "for i in range(10):\n    x = sum([i])\n",
        "for a in range(5):\n    for b in range(5):\n        y = math.sqrt(a)\n",
        "eval('1')\nglobal z\n",
        "def f():\n    return 1\n",
    ]
    for _ in range(30):
        sources = [
            {"name": f"f{i}.py", "source": rng.choice(snippets)}
            for i in range(rng.randint(0, 4))
        ]
        assert rank_python_hotspots(sources, backend="rust") == rank_python_hotspots(
            sources, backend="python"
        )
        py_us = rng.uniform(0.0, 200.0)
        rs_us = rng.uniform(0.0, 200.0)
        ipc_us = rng.uniform(0.0, 50.0)
        calls = rng.randint(1, 10)
        assert estimate_ffi_breakeven(
            py_us, rs_us, ipc_overhead_us=ipc_us, calls_per_batch=calls, backend="rust"
        ) == estimate_ffi_breakeven(
            py_us, rs_us, ipc_overhead_us=ipc_us, calls_per_batch=calls, backend="python"
        )


def test_fuzz_mcp_oversize_guard() -> None:
    oversized = "x" * (MAX_STDIN_LINE_BYTES + 16) + "\n"
    out = io.StringIO()
    run_stdio_server(io.StringIO(oversized), out)
    resp = json.loads(out.getvalue().strip())
    assert resp["error"]["code"] == -32600
