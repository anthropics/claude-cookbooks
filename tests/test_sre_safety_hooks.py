"""The SRE agent's safety hooks must block unsafe writes, as notebook 03 describes."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from claude_agent_sdk import ClaudeAgentOptions

SDK_DIR = Path(__file__).parent.parent / "claude_agent_sdk"
SRE_DIR = SDK_DIR / "site_reliability_agent"
NOTEBOOK = SDK_DIR / "03_The_site_reliability_agent.ipynb"

BASH = shutil.which("bash")

pytestmark = pytest.mark.skipif(BASH is None, reason="the hooks are bash scripts")


@pytest.fixture
def project(tmp_path):
    """An SRE project directory; the space checks that the hook path is quoted."""
    root = tmp_path / "sre project"
    root.mkdir()
    (root / "sre_mcp_server.py").touch()
    subprocess.run([sys.executable, SRE_DIR / "infra_setup.py"], cwd=root, check=True)  # noqa: S603
    return root


def run_hooks(root, tool, **tool_input):
    """Run the hooks that the notebook's agent options register for a tool."""
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    sources = ["".join(cell["source"]) for cell in cells if cell["cell_type"] == "code"]
    namespace = {
        "ClaudeAgentOptions": ClaudeAgentOptions,
        "MODEL": "",
        "Path": Path,
        "SRE_PROJECT_ROOT": str(root),
        "SYSTEM_PROMPT": "",
        "json": json,
        "os": os,
        "sys": sys,
    }
    exec(next(s for s in sources if "options = ClaudeAgentOptions(" in s), namespace)  # noqa: S102
    options = namespace["options"]
    assert options.hooks is None, "`hooks` drops shell-command dicts without an error"

    payload = json.dumps(
        {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input}
    )
    return [
        subprocess.run(  # noqa: S603
            [BASH, "-c", hook["command"]],
            input=payload,
            cwd=root,
            capture_output=True,
            text=True,
        )
        for matcher in json.loads(options.settings)["hooks"]["PreToolUse"]
        if matcher["matcher"] == tool
        for hook in matcher["hooks"]
    ]


@pytest.mark.parametrize(("size", "exit_code"), [(1, 2), (20, 0), (101, 2)])
def test_pool_size_edit(project, size, exit_code):
    [result] = run_hooks(
        project,
        "mcp__sre__edit_config_file",
        path="config/api-server.env",
        old_value="DB_POOL_SIZE=20",
        new_value=f"DB_POOL_SIZE={size}",
    )
    # Claude Code blocks the call only on exit code 2, and shows stderr to the agent.
    assert result.returncode == exit_code
    assert ("BLOCKED" in result.stderr) == (exit_code == 2)


@pytest.mark.parametrize(("size", "exit_code"), [(1, 2), (20, 0)])
def test_deploy_with_pool_size(project, size, exit_code):
    config = project / "config" / "api-server.env"
    config.write_bytes(config.read_bytes().replace(b"DB_POOL_SIZE=20", b"DB_POOL_SIZE=%d" % size))
    [result] = run_hooks(
        project, "mcp__sre__run_shell_command", command="docker-compose up -d api-server"
    )
    assert result.returncode == exit_code
    assert ("BLOCKED" in result.stderr) == (exit_code == 2)
