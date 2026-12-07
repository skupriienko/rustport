"""Typed data models for rustport-ffi-architect."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class SourceSpec:
    """Python source unit for hotspot ranking."""

    name: str
    source: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class BreakevenQuery:
    """Parameters for FFI/IPC breakeven estimation."""

    python_call_us: float
    rust_call_us: float
    ipc_overhead_us: float = 35.0
    calls_per_batch: int = 1

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
