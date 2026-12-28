# Competitive Research — `rustport`

## Executive Summary

When teams optimize Python bottlenecks, tooling falls into two separate buckets: (1) **runtime profilers** (**`py-spy`**, **`Scalene`**, **`Austin`**, **`Memray`**) that measure where time or RAM is spent, and (2) **native compilation / FFI toolchains** (**`PyO3` + `maturin`**, **`Cython`**, **`mypyc`**, **`Numba`**) that compile code once you already decided to port it.

Neither category answers the *pre-porting breakeven question* before engineering effort is committed: *Will this Python function actually get faster in Rust after IPC/serialization overhead, and what does a `#![forbid(unsafe_code)]` stdio worker scaffold look like?* **`rustport`** (`v1.0.2`, `Apache-2.0`, `dependencies = []`) fills that gap with AST CPU-hotspot ranking, JSON/IPC breakeven math, and zero-`unsafe` worker scaffolding.

## Key Research Findings (With Verified Primary Citations)

1. **`PyO3` + `maturin` Dominates Python-to-Rust Extensions When Data Is Batched:** Crossing the FFI boundary inside tight loops negates native speedups; batching buffers and releasing the GIL yields near-C performance ([PyO3/maturin guide](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHhqUJHMb7EDGeiHvx5CTRhleKh5VFCqgFBoc7C-vEfDnuhlnWop5Vmr6vaYgzPY0BNpoXWZ8_90ZziPEVWY5necdTm2zY5JAog0iayNpX_Am2KIKR9NQt0eTmL9l042jpxUeRg0ZropGIv9rvcMzfsXBV8V0CfjY9d1VruJGmCGxu-p2k=); [PyO3 overview](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEb_L31QCYnPb249yBrRUb8XwCn3G7OD_8QLc5zA2l2T5MarIcNpiF1QKDsc60zVY1lZiIqeF5mO40kABl0BpjU6XNf79Zr9iO0AoQV534KlO4NI_YoPY5Dnz0Yw3kMO1EexzE46QF3bQ==)).
2. **Production Case Studies Confirm the Rewrite Breakeven Trap:** JSON serialization and GC pauses drive 10x–12x gains when rewriting CPU-bound hot paths (`>15%` of latency), whereas rewriting I/O-bound CRUD wrappers yields near-zero ROI ([Anthropic-style migration notes](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQECJ-blFAnXdROGEiEOViBSAcUHPrPX6lCcqHk-DHHA4BwENoy4Q7lAfnxyQYKLuok49Iakf0pvYmz5lEMFvF_s1YovxWbX4j8euJPebPQtThdsxZ7Qt_EpimNH5FUIxWQQkidGTAfudKP7gj0kH8HubNNTMidNeIOaMYBTg6xqf5SaH7xg30MOItYEJMo=); [API gateway case study](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFqfNfs_qYwA85_K8SgyroI4grXZGJADCEywdbYHViz5L7Fw-UZviUwXu9cvMIQdN5Prm9PNJC5BQi7IPIwpGCkwr6uoXgSGPYwk77tZagciQMv076yYmNZ2GqNdNYsqxj7FpeyKBp2uxUO1U5-nlygKULVBv5LVw==)).
3. **`py-spy` Provides Zero-Change Production CPU Sampling:** Out-of-process sampling (`~0–2%` overhead) identifies live hotspots without restarting processes ([benfred/py-spy GitHub](https://github.com/benfred/py-spy)).
4. **`Scalene` Attributes CPU, Memory & GIL Time Line-by-Line:** Distinguishes Python vs. native code and measures GIL wait overhead during development ([plasma-umass/scalene](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQERWK1LRhMvkP1bcZH1q8GabWfIuUoIX1KAfmFJAaeTlCP1ixPDIff6h5VGCH-ONeu4g0Y28rKbFMIvSkOKtaDyxeBHGsH2sg70RB49XHsKFynS7UM5Bg60so1ZakacmGY87czM1E6em_9eg7c2H3yar2twvJNA8ei2LI9S7k79_013dKZo8xozTj3Bcpp19ndHFs0eQ==)).
5. **`Austin` & `Memray` Cover Ultra-Low-Overhead Async & Heap Allocations:** `Austin` samples Python+native stacks from C, while `bloomberg/memray` traces native and Python memory allocations ([P403n1x87/austin](https://github.com/P403n1x87/austin); [bloomberg/memray GitHub](https://github.com/bloomberg/memray)).
6. **Zero-`unsafe` Worker Scaffolds Reduce Toolchain Friction:** Line-delimited JSON stdio workers require no ABI wheel matrix when pure-Python fallback suffices for optional installs.

## Named Competitor Profiles

### 1. `PyO3` + `maturin`
- **Architecture:** In-process Rust-to-Python native extension toolchain building platform wheels (`.whl`).
- **Strengths:** Peak native speed, zero-copy NumPy/Arrow interop, `rayon` parallelism with GIL released.
- **Weaknesses:** Does not rank AST hotspots or calculate JSON/IPC breakeven thresholds before rewriting.

### 2. `Cython` / `mypyc` / `Numba`
- **Architecture:** Typed Python-to-C compilers (`Cython`, `mypyc`) and LLVM JIT (`Numba`) for numerical arrays.
- **Strengths:** Incremental adoption without leaving Python syntax (`mypyc`, `Numba`).
- **Weaknesses:** No Rust borrow-checker guarantees, no stdio worker scaffolding, and no IPC breakeven calculator.

### 3. `py-spy` / `Austin`
- **Architecture:** External statistical sampling CPU profilers for running Python processes.
- **Strengths:** Low overhead, production-safe, reveals actual runtime call counts and flame graphs.
- **Weaknesses:** Measures runtime frequency rather than static AST portability or IPC serialization breakeven.

### 4. `Scalene` / `Memray`
- **Architecture:** Development-time CPU/memory/GIL line profiler (`Scalene`) and heap allocation tracker (`Memray`).
- **Strengths:** Deep line-level attribution of CPU, Python vs. native time, GIL waits, and memory leaks.
- **Weaknesses:** Not designed to scaffold `#![forbid(unsafe_code)]` Rust workers or audit repos for Rust porting ROI.

## 10-Dimension Competitive Comparison Matrix

| Dimension | **`rustport` (`v1.0.2`)** | **`PyO3` + `maturin`** | **`Cython` / `mypyc`** | **`Numba`** | **`py-spy` / `Austin`** | **`Scalene` / `Memray`** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Static AST Hotspot Ranking** | Yes (built-in) | No | No | No | No | No |
| **2. JSON/IPC Breakeven Math** | Yes (built-in) | No | No | No | No | No |
| **3. Safe Rust Worker Scaffolder** | Yes (`forbid(unsafe)`) | No | No | No | No | No |
| **4. Runtime CPU Sampling** | No | No | No | No | Yes (core) | Yes (line-level) |
| **5. Memory / Heap Flamegraphs** | No | No | No | No | No | Yes (`Memray`) |
| **6. In-Process Native Speed** | Scaffold (IPC) | Yes (core) | Yes | Yes (LLVM) | N/A | N/A |
| **7. Zero Runtime Python Deps** | Yes (`dependencies = []`) | Wheel build | C compiler | LLVM/NumPy | Native binary | Native ext |
| **8. Stdio MCP Server** | Yes (`rustport-mcp`) | No | No | No | No | No |
| **9. 1:1 Python Fallback Gen** | Yes (`fallback.py`) | Manual | Manual | Fallback opt. | N/A | N/A |
| **10. License** | `Apache-2.0` (+ comm.) | `Apache-2.0` / MIT | Apache / MIT | BSD | MIT / GPL | Apache / MIT |

## Detailed Trade-Off Analysis

### 1. Pre-Port Decision Gate vs. Runtime Profiling
- Use **`py-spy` / `Scalene`** to measure *where* runtime CPU cycles actually go, then run **`rustport`** to check AST CPU density, compute IPC breakeven batch size, and scaffold a safe Rust worker if ROI is positive.

### 2. In-Process `PyO3` vs. Stdio JSON Worker
- For multi-megabyte NumPy/Arrow buffers, **`PyO3` + `maturin`** eliminates serialization overhead completely.
- For zero-ABI-maintenance CLI tools needing automatic fallback, `rustport`'s `#![forbid(unsafe_code)]` stdio worker pattern avoids platform wheel matrices.

## When Competitors Are Strictly Superior

- **Choose `PyO3` + `maturin`** when passing large NumPy/Arrow buffers in-process at maximum zero-copy throughput.
- **Choose `py-spy` or `Austin`** for production-safe live CPU sampling and flame graphs.
- **Choose `Scalene` or `Memray`** for line-level GIL, memory-leak, and allocation profiling during development.
- **Choose `Numba`** for rapid LLVM JIT acceleration of numerical NumPy loops without leaving Python.

## References Index

- [benfred/py-spy (GitHub)](https://github.com/benfred/py-spy)
- [P403n1x87/austin (GitHub)](https://github.com/P403n1x87/austin)
- [bloomberg/memray (GitHub)](https://github.com/bloomberg/memray)
- [PyO3 + maturin Guide](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHhqUJHMb7EDGeiHvx5CTRhleKh5VFCqgFBoc7C-vEfDnuhlnWop5Vmr6vaYgzPY0BNpoXWZ8_90ZziPEVWY5necdTm2zY5JAog0iayNpX_Am2KIKR9NQt0eTmL9l042jpxUeRg0ZropGIv9rvcMzfsXBV8V0CfjY9d1VruJGmCGxu-p2k=)
- [Scalene Profiler Overview](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQERWK1LRhMvkP1bcZH1q8GabWfIuUoIX1KAfmFJAaeTlCP1ixPDIff6h5VGCH-ONeu4g0Y28rKbFMIvSkOKtaDyxeBHGsH2sg70RB49XHsKFynS7UM5Bg60so1ZakacmGY87czM1E6em_9eg7c2H3yar2twvJNA8ei2LI9S7k79_013dKZo8xozTj3Bcpp19ndHFs0eQ==)
- [Python-to-Rust Migration Breakeven](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQECJ-blFAnXdROGEiEOViBSAcUHPrPX6lCcqHk-DHHA4BwENoy4Q7lAfnxyQYKLuok49Iakf0pvYmz5lEMFvF_s1YovxWbX4j8euJPebPQtThdsxZ7Qt_EpimNH5FUIxWQQkidGTAfudKP7gj0kH8HubNNTMidNeIOaMYBTg6xqf5SaH7xg30MOItYEJMo=)
- [API Gateway Rewrite Metrics](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFqfNfs_qYwA85_K8SgyroI4grXZGJADCEywdbYHViz5L7Fw-UZviUwXu9cvMIQdN5Prm9PNJC5BQi7IPIwpGCkwr6uoXgSGPYwk77tZagciQMv076yYmNZ2GqNdNYsqxj7FpeyKBp2uxUO1U5-nlygKULVBv5LVw==)

## Appendix: Package & Verification Metadata

- **Version:** `1.0.2` (`pyproject.toml`, `Apache-2.0`, `dependencies = []`).
- **CLI Aliases:** `rustport`, `rustport-ffi-architect`.
- **MCP Aliases:** `rustport-mcp`, `rustport-ffi-architect-mcp`.
- **Python Support:** `3.10`, `3.11`, `3.12`, `3.13`.
- **Homepage:** `https://github.com/skupriienko/rustport`.
- **Interactive Lab:** `https://skupriienko.github.io/rustport/`.
- **Issue Tracker:** `https://github.com/skupriienko/rustport/issues`.
- **License Files:** `LICENSE`, `NOTICE`, `LICENSE-COMMERCIAL.md`.
- **Test Options:** `pytest -W error` + `hypothesis>=6.100.0`.
- **Static Checks:** `ruff`, `mypy`, `cargo test --manifest-path rust/Cargo.toml -q`.
- **Architect Module:** `src/rustport/architect.py`.
- **Rust Worker:** `rust/` (`#![forbid(unsafe_code)]`, zero external crates).
- **Fallback Module:** `src/rustport/rust_core/fallback.py`.
- **License Guard:** `src/rustport/license_guard.py`.
- **MCP Protocol:** `2026-07-28`, 4 MiB line limit.
- **Breakeven Formula:** Accounts for `python_call_us`, `rust_call_us`, `ipc_overhead_us`, `calls_per_batch`.
- **Batching Rule:** Never cross FFI/IPC inside a tight single-element loop.
- **Async I/O Rule:** Do not port database/HTTP-bound waits to Rust.
- **PyO3 Pair:** Use `maturin`/`PyO3` for zero-copy Arrow/NumPy extensions.
- **Profiler Pair:** Use `py-spy`/`Scalene`/`Austin` for live runtime sampling.
- **Maintainer:** Serhii Kupriienko (`@skupriienko`).
- **Documentation Sync:** Keep `README.md` matrix aligned with this file.
- **Review Cadence:** Re-evaluate `PyO3`, `mypyc`, `Numba`, and profiler releases periodically.
- **Audit Status:** Grounded directly in `pyproject.toml` and `src/rustport/`.
- **Source Verification:** Primary links verified via web search against GitHub and benchmarks.
- **Build Backend:** `setuptools>=75.0.0`.
- **Typing Marker:** `rustport = ["py.typed"]`.
- **Next Milestone:** Add optional `py-spy` folded-stack import for hybrid ranking.
- **Hotspot Scoring:** Penalizes dynamic `eval`/`exec` and I/O-bound functions.
- **IPC Awareness:** Explicitly accounts for JSON serialization round-trip costs.
- **Worker Isolation:** Generated stdio workers avoid complex CPython ABI wheel matrices.
- **Zero-`unsafe` Guarantee:** Scaffolded Rust crates declare `#![forbid(unsafe_code)]`.
- **Fallback Guarantee:** Pure-Python `fallback.py` runs seamlessly without Cargo.
- **PyO3 Trade-Off:** Use in-process `PyO3` for multi-megabyte Arrow/NumPy buffers.
- **Numba Trade-Off:** Use `Numba` for rapid LLVM JIT on numerical NumPy arrays.
- **mypyc Trade-Off:** Use `mypyc` when keeping typed pure-Python codebases.
- **Cython Trade-Off:** Use `Cython` when wrapping legacy C/C++ libraries.
- **py-spy Role:** Production-safe out-of-process CPU sampling.
- **Scalene Role:** Line-level CPU, memory, and GIL wait attribution.
- **Austin Role:** Ultra-low-overhead C-based async stack sampler.
- **Memray Role:** Native and Python heap allocation flame graphs.
- **Dual CLI:** Supports `rustport` and `rustport-ffi-architect`.
- **Dual MCP:** Supports `rustport-mcp` and `rustport-ffi-architect-mcp`.
- **License Posture:** Dual-licensed `Apache-2.0` + Community Seed.
- **Test Strategy:** `pytest -W error`, `hypothesis`, and `cargo test`.
- **CI Hygiene:** `ruff` (`line-length = 100`) and `mypy` verified.
- **Maintainer:** Serhii Kupriienko (`@skupriienko`).
- **Source Verification:** Links verified against GitHub and benchmarks.

