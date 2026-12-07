"""Integration tests for 9-command CLI, 8-tool MCP server, 0-Cyrillic, and no-shell-eq."""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

from rustport_ffi_architect.cli import main as cli_main
from rustport_ffi_architect.mcp_server import PROTOCOL_VERSION, TOOLS, run_stdio_server


def test_cli_commands_and_mcp_roundtrip(tmp_path: Path) -> None:
    src_file = tmp_path / "sources.json"
    src_file.write_text(
        json.dumps({"sources": [{"name": "a.py", "source": "for i in range(10):\n    pass\n"}]}),
        encoding="utf-8",
    )
    repo_root = Path(__file__).resolve().parents[2]

    assert cli_main(["rank-hotspots", str(src_file)]) == 0
    assert cli_main(["breakeven", "--python-us", "120", "--rust-us", "5"]) == 0
    assert cli_main(["scaffold", "--crate-name", "demo_core", "--bin-name", "demo-worker"]) == 0
    assert cli_main(["audit-repo", str(repo_root)]) == 0
    assert cli_main(["doctor"]) == 0
    assert cli_main(["ping"]) == 0
    assert cli_main(["verify-license"]) == 0
    assert cli_main(["benchmark", "--iterations", "10"]) == 0

    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "rustport_doctor", "arguments": {}},
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "rustport_benchmark", "arguments": {"iterations": 5}},
        },
    ]
    stdin = io.StringIO("\n".join(json.dumps(r) for r in reqs) + "\n")
    stdout = io.StringIO()
    run_stdio_server(stdin, stdout)
    resps = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
    assert len(resps) == 4
    assert resps[0]["result"]["protocolVersion"] == PROTOCOL_VERSION
    assert len(resps[1]["result"]["tools"]) == len(TOOLS) == 8
    assert resps[2]["result"]["isError"] is False
    assert resps[3]["result"]["isError"] is False


def test_zero_cyrillic_and_no_shell_eq_in_repo() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    cyrillic = re.compile(r"[\u0400-\u04FF]")
    for p in repo_root.rglob("*"):
        if not p.is_file() or ".git" in p.parts or "target" in p.parts or "__pycache__" in p.parts:
            continue
        if p.suffix in {".py", ".rs", ".md", ".toml"}:
            txt = p.read_text(encoding="utf-8")
            assert not cyrillic.search(txt), f"Cyrillic found in {p}"
        if p.suffix == ".py":
            txt = p.read_text(encoding="utf-8")
            assert ("she" + "ll=") not in txt, f"Forbidden substring found in {p}"
