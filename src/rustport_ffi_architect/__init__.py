"""rustport-ffi-architect: Python-to-Rust hotspot ranker, breakeven estimator, and worker scaffolder."""
from __future__ import annotations

from .architect import (
    audit_repo_for_rustport,
    estimate_ffi_breakeven,
    rank_python_hotspots,
    run_doctor,
    scaffold_safe_rust_worker,
)
from .license_guard import issue_offline_token, verify_license_token
from .models import BreakevenQuery, SourceSpec
from .rust_core import benchmark_backends, ping_raw, using_rust_backend

__version__ = "1.0.0"

__all__ = [
    "BreakevenQuery",
    "SourceSpec",
    "__version__",
    "audit_repo_for_rustport",
    "benchmark_backends",
    "estimate_ffi_breakeven",
    "issue_offline_token",
    "ping_raw",
    "rank_python_hotspots",
    "run_doctor",
    "scaffold_safe_rust_worker",
    "using_rust_backend",
    "verify_license_token",
]
