"""Unit tests for notebook test utility functions."""

from __future__ import annotations

from tests.notebook_tests.utils import (
    CellInfo,
    extract_pip_dependencies,
    validate_no_hardcoded_secrets,
)


def _code_cell(source: str, index: int = 0) -> CellInfo:
    return CellInfo(
        index=index,
        cell_type="code",
        execution_count=1,
        source=source,
        outputs=[],
    )


class TestValidateNoHardcodedSecrets:
    """Tests for hardcoded API key detection."""

    def test_allows_admin_key_prefix_validation(self) -> None:
        cell = _code_cell('if not self.api_key.startswith("sk-ant-admin"):\n    raise ValueError()')
        assert validate_no_hardcoded_secrets([cell]) == []

    def test_allows_short_api_key_prefix_reference(self) -> None:
        cell = _code_cell('assert key.startswith("sk-ant-api")')
        assert validate_no_hardcoded_secrets([cell]) == []

    def test_flags_realistic_anthropic_api_key(self) -> None:
        cell = _code_cell('api_key = "sk-ant-api03-abcdefghijklmnopqrstuvwxyz123456"')
        issues = validate_no_hardcoded_secrets([cell])
        assert len(issues) == 1
        assert "Cell 0" in issues[0]

    def test_flags_realistic_anthropic_admin_key(self) -> None:
        cell = _code_cell('admin_key = "sk-ant-admin01-abcdefghijklmnopqrstuvwxyz123456"')
        issues = validate_no_hardcoded_secrets([cell])
        assert len(issues) == 1
        assert "Cell 0" in issues[0]

    def test_flags_hardcoded_dict_assignment(self) -> None:
        cell = _code_cell('config = {"ANTHROPIC_API_KEY": "my-secret-key"}')
        issues = validate_no_hardcoded_secrets([cell])
        assert len(issues) == 1


class TestExtractPipDependencies:
    """Tests for pip dependency extraction from notebook cells."""

    def test_single_line_pip_install(self) -> None:
        cell = _code_cell("%pip install -q anthropic>=0.40.0 pydantic[email]==2.9.0")
        deps = extract_pip_dependencies([cell])
        assert set(deps) == {"anthropic", "pydantic"}

    def test_multiline_backslash_continued_pip_install(self) -> None:
        cell = _code_cell(
            "%pip install -qU \\\n"
            "    langchain==0.3.0 \\\n"
            "    langchain-anthropic>=0.2.0 \\\n"
            "    pinecone-client"
        )
        deps = extract_pip_dependencies([cell])
        assert set(deps) == {"langchain", "langchain-anthropic", "pinecone-client"}
        assert "\\" not in deps

    def test_multiline_crlf_backslash_continued_pip_install(self) -> None:
        cell = _code_cell("!pip install -q \\\r\n    anthropic \\\r\n    pyyaml")
        deps = extract_pip_dependencies([cell])
        assert set(deps) == {"anthropic", "pyyaml"}
        assert "\\" not in deps

    def test_multiple_pip_install_lines_in_one_cell(self) -> None:
        cell = _code_cell("%pip install -q anthropic\n!pip install -U requests")
        deps = extract_pip_dependencies([cell])
        assert set(deps) == {"anthropic", "requests"}
