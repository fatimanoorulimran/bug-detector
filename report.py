import json
import os
import time

ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def save_reports(analysis, explanation, out_dir, source_path="run"):
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.splitext(os.path.basename(source_path))[0]
    base = os.path.join(out_dir, name + "_" + time.strftime("%Y%m%d_%H%M%S"))

    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump({"analysis": analysis.model_dump(),
                   "explanation": explanation.model_dump()}, f, indent=2)

    found = {x.bug_id: x for x in analysis.findings}
    lines = ["# Bug report", ""]
    for e in sorted(explanation.explanations, key=lambda x: ORDER[x.severity]):
        lines += [f"## {e.bug_id} - {e.severity.upper()}", ""]
        x = found.get(e.bug_id)
        if x:
            lines += [f"File {x.file}, function {x.function}, "
                      f"lines {x.line_start}-{x.line_end}", "",
                      f"**Evidence:** {x.evidence}", ""]
        lines += [f"**Root cause:** {e.root_cause}", "", e.plain_explanation, "",
                  "Original:", "```python", e.original_snippet, "```", "",
                  "Fixed:", "```python", e.fixed_snippet, "```", "",
                  f"**Why it works:** {e.why_fix_works}", ""]

    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return base