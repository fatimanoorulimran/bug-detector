
import subprocess
import json
import os
import sys

from crewai.tools import tool


@tool("Static Checker")
def static_checker(path: str) -> str:
    """Run Bandit, Pylint, and Flake8 on a Python file and return detected issues."""

    if not os.path.isfile(path):
        return f"ERROR: File not found: {path}"

    results = {}

    checks = {
        "bandit": [
            sys.executable, "-m", "bandit",
            "-f", "json", path
        ],
        "pylint": [
            sys.executable, "-m", "pylint",
            "--output-format=json", path
        ],
        "flake8": [
            sys.executable, "-m", "flake8",
            "--format=%(row)d:%(col)d:%(code)s:%(text)s",
            path
        ],
    }

    for tool_name, command in checks.items():
        try:
            process = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=60
            )

            output = process.stdout.strip()

            if tool_name == "bandit":
                try:
                    data = json.loads(output or "{}")
                    results["bandit"] = data.get("results", [])
                except json.JSONDecodeError:
                    results["bandit"] = {
                        "error": process.stderr.strip() or output
                    }

            elif tool_name == "pylint":
                try:
                    results["pylint"] = json.loads(output or "[]")
                except json.JSONDecodeError:
                    results["pylint"] = {
                        "error": process.stderr.strip() or output
                    }

            else:
                results["flake8"] = [
                    line for line in output.splitlines() if line.strip()
                ]

        except subprocess.TimeoutExpired:
            results[tool_name] = {"error": "Tool timed out"}

        except Exception as e:
            results[tool_name] = {"error": str(e)}

    return json.dumps(results, indent=2)
