
from crewai.tools import tool
import os

@tool("File Reader")
def file_reader(path: str, start_line: int = 1, end_line: int = 0) -> str:
    """Read a Python file and return numbered lines.
    Reads maximum 300 lines per call."""

    try:
        if not os.path.isfile(path):
            return f"ERROR: File not found: {path}"

        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        total = len(lines)

        if start_line < 1 or start_line > total:
            return f"ERROR: Invalid start_line. File has {total} lines."

        end = min(end_line or total, start_line + 299, total)

        body = "".join(
            f"{i}: {lines[i - 1]}"
            for i in range(start_line, end + 1)
        )

        return (
            f"[file has {total} lines; "
            f"showing {start_line}-{end}]\n{body}"
        )

    except Exception as e:
        return f"ERROR: Cannot read {path}: {e}"
