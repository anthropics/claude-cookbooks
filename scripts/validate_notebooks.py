#!/usr/bin/env python3
"""Validate notebook structure and content."""

import json
import sys
from pathlib import Path

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def validate_notebook(path: Path) -> list[str]:
    """Validate a single notebook."""
    try:
        with open(path, encoding="utf-8") as f:
            nb = json.load(f)
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON: {exc}"]
    except (OSError, UnicodeDecodeError) as exc:
        return [f"Cannot read notebook: {exc}"]

    if not isinstance(nb, dict) or not isinstance(nb.get("cells"), list):
        return ["Expected a notebook with a list of cells"]

    issues = []
    for i, cell in enumerate(nb["cells"]):
        if not isinstance(cell, dict) or not isinstance(cell.get("cell_type"), str):
            issues.append(f"Cell {i}: Expected an object with a cell_type")
            continue

        if not cell.get("source"):
            issues.append(f"Cell {i}: Empty cell found")

        if cell["cell_type"] != "code":
            continue

        outputs = cell.get("outputs", [])
        if not isinstance(outputs, list):
            issues.append(f"Cell {i}: Expected a list of outputs")
            continue

        for j, output in enumerate(outputs):
            if not isinstance(output, dict):
                issues.append(f"Cell {i}, output {j}: Expected an object")
            elif output.get("output_type") == "error":
                issues.append(f"Cell {i}: Contains error output")

    return issues


def main():
    """Check notebooks passed as arguments."""
    has_issues = False

    # Get notebook paths from command line arguments
    notebooks = [Path(arg) for arg in sys.argv[1:] if arg.endswith(".ipynb")]

    if not notebooks:
        print("⚠️ No notebooks to validate")
        sys.exit(0)

    for notebook in notebooks:
        issues = validate_notebook(notebook)
        if issues:
            has_issues = True
            print(f"\n❌ {notebook}:")
            for issue in issues:
                print(f"  - {issue}")

    if not has_issues:
        print(f"✅ All {len(notebooks)} notebook(s) validated successfully")
    else:
        print("\n❌ Found issues that must be fixed before committing")

    # Exit with error if issues found in changed files
    sys.exit(1 if has_issues else 0)


if __name__ == "__main__":
    main()
