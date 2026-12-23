"""Regression tests for decision matrix JSON input decoding."""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "claude_agent_sdk"
    / "chief_of_staff_agent"
    / "scripts"
    / "decision_matrix.py"
)


class DecisionMatrixInputTests(unittest.TestCase):
    def run_matrix(self, winner, criterion, *, escaped=False, newline="\n"):
        spec = importlib.util.spec_from_file_location("decision_matrix", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        payload = {
            "options": [
                {"name": winner, criterion: 9},
                {"name": "Alternative", criterion: 3},
            ],
            "criteria": [{"name": criterion, "weight": 1.0}],
        }

        def open_with_legacy_locale(filename, mode="r", *args, **kwargs):
            # Use a real decoder so the regression also runs on UTF-8 hosts.
            if "b" not in mode and kwargs.get("encoding") is None:
                kwargs["encoding"] = "cp1254"
            return open(filename, mode, *args, **kwargs)

        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "options.json"
            text = json.dumps(payload, ensure_ascii=escaped, indent=2)
            input_path.write_bytes((text.replace("\n", newline) + newline).encode("utf-8"))
            output = io.StringIO()
            with (
                patch.object(module, "open", open_with_legacy_locale, create=True),
                patch.object(
                    sys, "argv", [str(SCRIPT), "--input", str(input_path), "--format", "json"]
                ),
                contextlib.redirect_stdout(output),
            ):
                module.main()

        result = json.loads(output.getvalue())
        self.assertEqual(result["winner"], winner)
        self.assertEqual([option["name"] for option in result["options"]], [winner, "Alternative"])
        self.assertEqual(result["options"][0]["scores"], {criterion: 9})
        self.assertEqual(result["options"][0]["total"], 9)
        self.assertEqual(result["analysis"]["key_differentiators"], [criterion])

    def test_raw_utf8_names_and_criteria(self):
        self.run_matrix("\u0130zmir", "k\u00e2r")

    def test_raw_utf8_with_bytes_undefined_in_legacy_locale(self):
        self.run_matrix("\u6771\u4eac", "quality")

    def test_raw_utf8_with_crlf(self):
        self.run_matrix("M\u00fcnchen", "qualit\u00e9", newline="\r\n")

    def test_escaped_unicode_names_and_criteria(self):
        self.run_matrix("\u6771\u4eac", "k\u00e2r", escaped=True)

    def test_ascii_input(self):
        self.run_matrix("First", "quality")


if __name__ == "__main__":
    unittest.main()
