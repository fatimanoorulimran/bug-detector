import json
import os
import ast
import subprocess
import sys
import tempfile

from crewai.tools import tool

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The tool only runs files from these folders (safety)
ALLOWED_DIRS = [
    os.path.join(PROJECT_ROOT, "samples"),
    os.path.join(PROJECT_ROOT, "uploads"),
    os.path.join(PROJECT_ROOT, "tests"),
]

TIMEOUT_SECONDS = 5


def _is_allowed(path: str) -> bool:
    real = os.path.realpath(path)
    return any(
        real.startswith(os.path.realpath(folder) + os.sep)
        for folder in ALLOWED_DIRS
    )


def check_file(path: str, stdin_text: str = "") -> dict:
    """Plain Python function (easy to test). Returns a dict."""

    path = os.path.abspath(path)

    if not os.path.isfile(path):
        return {"error": f"File not found: {path}"}

    if not _is_allowed(path):
        return {"error": "Refused: file must be inside samples/, uploads/ or tests/"}

    result = {"file": path, "syntax": {"ok": True}, "runtime": None}

    # 1) Syntax check (does not execute the code)
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            ast.parse(f.read(), filename=path)
    except SyntaxError as e:
        result["syntax"] = {
            "ok": False,
            "error_type": type(e).__name__,
            "line": e.lineno,
            "message": e.msg,
        }
        result["runtime"] = {"skipped": "syntax error present"}
        return result

    # 2) Runtime check (runs the code in a separate process)
    try:
        process = subprocess.run(
            [sys.executable, "-I", path],
            input=stdin_text,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            cwd=tempfile.gettempdir(),
        )
    except subprocess.TimeoutExpired:
        result["runtime"] = {
            "ok": False,
            "error_type": "Timeout",
            "message": f"Ran longer than {TIMEOUT_SECONDS}s (possible infinite loop)",
        }
        return result

    if process.returncode == 0:
        result["runtime"] = {"ok": True, "stdout": process.stdout.strip()[:500]}
        return result

    lines = process.stderr.strip().splitlines()
    last = lines[-1] if lines else "Unknown error"
    error_type = last.split(":")[0]

    # Find the line number inside the checked file
    line_no = None
    for text in reversed(lines):
        if 'File "' in text and ", line " in text and os.path.basename(path) in text:
            try:
                line_no = int(text.split(", line ")[1].split(",")[0])
            except ValueError:
                pass
            break

    if error_type == "EOFError":
        result["runtime"] = {
            "ok": True,
            "note": "Program waits for keyboard input (input()). Not a bug.",
        }
        return result

    result["runtime"] = {
        "ok": False,
        "error_type": error_type,
        "line": line_no,
        "message": last,
        "stdout": process.stdout.strip()[:300],
    }
    return result


@tool("Runtime Checker")
def runtime_checker(path: str) -> str:
    """Check a Python file for syntax errors and runtime errors.
    Returns JSON with the error type, line number and message.
    Only files in samples/, uploads/ or tests/ can be checked."""

    return json.dumps(check_file(path), indent=2)