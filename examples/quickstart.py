"""Runnable quickstart example for rustport."""
from __future__ import annotations

import json

from rustport import (
    estimate_ffi_breakeven,
    rank_python_hotspots,
    run_doctor,
    scaffold_safe_rust_worker,
)


def main() -> None:
    sources = [
        {
            "name": "cpu_kernel.py",
            "source": (
                "def score_matrix(rows: int, cols: int) -> int:\n"
                "    total = 0\n"
                "    for r in range(rows):\n"
                "        for c in range(cols):\n"
                "            total += (r * c) ^ (r + c)\n"
                "    return total\n"
            ),
        },
        {
            "name": "io_glue.py",
            "source": (
                "import json\n"
                "def parse_config(raw: str) -> dict:\n"
                "    return json.loads(raw)\n"
            ),
        },
    ]

    hotspots = rank_python_hotspots(sources)
    breakeven = estimate_ffi_breakeven(
        python_call_us=180.0,
        rust_call_us=12.0,
        ipc_overhead_us=35.0,
        calls_per_batch=1,
    )
    scaffold = scaffold_safe_rust_worker(
        crate_name="matrix_worker_core",
        bin_name="matrix-worker",
        ops=["score_matrix"],
    )
    doctor = run_doctor()

    print("=== Doctor ===")
    print(json.dumps(doctor, indent=2))
    print("\n=== Hotspot Ranking ===")
    print(json.dumps(hotspots, indent=2))
    print("\n=== FFI Breakeven ===")
    print(json.dumps(breakeven, indent=2))
    print("\n=== Scaffolded Files ===")
    print(list(scaffold.get("files", {}).keys()))


if __name__ == "__main__":
    main()
