"""The SRE MCP server and its generated files must also work on Windows."""

import json
import subprocess
import sys
from pathlib import Path

SRE_DIR = Path(__file__).parent.parent / "claude_agent_sdk" / "site_reliability_agent"


def generate_files(directory):
    subprocess.run([sys.executable, SRE_DIR / "infra_setup.py"], cwd=directory, check=True)  # noqa: S603


def test_generated_files_are_ascii(tmp_path):
    generate_files(tmp_path)
    files = [path for path in tmp_path.rglob("*") if path.is_file()]
    assert files
    assert [path.name for path in files if not path.read_bytes().isascii()] == []


def test_reads_generated_config_over_stdio(tmp_path):
    server = tmp_path / "sre_mcp_server.py"
    server.write_bytes((SRE_DIR / "sre_mcp_server.py").read_bytes())
    generate_files(tmp_path)

    requests = [
        {"id": 1, "method": "initialize"},
        {
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "read_config_file",
                "arguments": {"path": "config/api-server.env"},
            },
        },
    ]
    result = subprocess.run(  # noqa: S603
        [sys.executable, server],
        input="".join(json.dumps(request) + "\n" for request in requests).encode(),
        cwd=tmp_path,
        capture_output=True,
        timeout=30,
    )

    responses = [json.loads(line) for line in result.stdout.splitlines()]
    assert [response["id"] for response in responses] == [1, 2], result.stderr.decode()
    assert "DB_POOL_SIZE=20" in responses[1]["result"]["content"][0]["text"]


def test_writes_postmortem_as_utf8_over_stdio(tmp_path):
    server = tmp_path / "sre_mcp_server.py"
    server.write_bytes((SRE_DIR / "sre_mcp_server.py").read_bytes())

    arguments = {"title": "DB pool 1 \u2192 20", "summary": "Fixed", "root_cause": "Pool size"}
    requests = [
        {
            "id": 1,
            "method": "tools/call",
            "params": {"name": "write_postmortem", "arguments": arguments},
        },
        {"id": 2, "method": "tools/list"},
    ]
    result = subprocess.run(  # noqa: S603
        [sys.executable, server],
        input="".join(json.dumps(request) + "\n" for request in requests).encode(),
        cwd=tmp_path,
        capture_output=True,
        timeout=30,
    )

    responses = [json.loads(line) for line in result.stdout.splitlines()]
    assert [response["id"] for response in responses] == [1, 2], result.stderr.decode()
    (report,) = tmp_path.rglob("postmortem_*.md")
    assert "DB pool 1 \u2192 20" in report.read_text(encoding="utf-8")
