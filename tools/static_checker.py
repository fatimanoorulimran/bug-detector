
import subprocess
import json
import os
import sys

from crewai.tools import tool


@tool("Static Checker")
def static_checker(path: str) -> str:
    """Run static analysis and return only important findings."""

    if not os.path.isfile(path):
        return f"ERROR: File not found: {path}"

    results = {}

    # Bandit: Security checks
    try:
        process = subprocess.run(
            [
                sys.executable, "-m", "bandit",
                "-f", "json", path
            ],
            capture_output=True,
            text=True,
            timeout=60
        )

        data = json.loads(process.stdout or "{}")

        results["bandit"] = [
            {
                "line": item.get("line_number"),
                "severity": item.get("issue_severity"),
                "confidence": item.get("issue_confidence"),
                "issue": item.get("issue_text"),
                "test_id": item.get("test_id")
            }
            for item in data.get("results", [])
            if item.get("test_id") not in ["B404", "B403"]
        ][:15]

    except Exception as e:
        results["bandit"] = {"error": str(e)}

    # Pylint: Only warnings and errors
    try:
        process = subprocess.run(
            [
                sys.executable, "-m", "pylint",
                "--output-format=json", path
            ],
            capture_output=True,
            text=True,
            timeout=60
        )

        data = json.loads(process.stdout or "[]")

        results["pylint"] = [
            {
                "line": item.get("line"),
                "type": item.get("type"),
                "symbol": item.get("symbol"),
                "message": item.get("message")
            }
            for item in data
            if item.get("type") in ["warning", "error", "fatal"]
        ][:15]

    except Exception as e:
        results["pylint"] = {"error": str(e)}

    # Flake8: Only genuine code issues
    try:
        process = subprocess.run(
            [
                sys.executable, "-m", "flake8",
                "--format=%(row)d:%(code)s:%(text)s",
                path
            ],
            capture_output=True,
            text=True,
            timeout=60
        )

        important_codes = ("E722", "F821")

        results["flake8"] = [
            line for line in process.stdout.splitlines()
            if line.split(":")[1].startswith(important_codes)
        ][:15]

    except Exception as e:
        results["flake8"] = {"error": str(e)}

    return json.dumps(results, indent=2)
