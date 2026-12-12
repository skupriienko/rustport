# Changelog

All notable changes to this project will be documented in this file.

## [1.0.2] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.0.1] - 2026-12-08

- Renamed package and distribution from `rustport-ffi-architect` to `rustport` (with backward-compatible CLI aliases `rustport-ffi-architect` and `rustport-ffi-architect-mcp`).
- Updated `pyproject.toml` description, scripts, URLs, and package data.
- Verified Rust (`cargo test` / `cargo build --release`) and Python (`pytest`) parity, CLI subcommands, and added `examples/quickstart.py` and `docs/spec.md`.
- Polished `README.md` with accurate API/CLI examples and required specialist sections.
