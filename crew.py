import json
import os

from crewai import Crew, Process
from tools.runtime_checker import check_file

from config import get_llm
from agents.analyzer import build_analyzer, build_analysis_task
from schemas import AnalysisReport

# Agent 2 (the explainer). Used only if the file exists.
try:
    from agents.explainer import build_explainer, build_explanation_task
    HAS_EXPLAINER = True
except ImportError:
    HAS_EXPLAINER = False

MAX_ATTEMPTS = 2   # first try + one retry if Agent 1 returns invalid JSON


def _clean_json(text: str) -> str:
    """Remove ```json fences if the model added them."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return text.strip()

TOOL_LABELS = {
    "file_reader": "Reading the source code",
    "runtime_checker": "Running syntax and runtime checks",
    "ast_parser": "Parsing the code structure (AST)",
    "static_checker": "Running static security checks",
    "risk_scorer": "Scoring the risk of each finding",
}


def _describe_step(step) -> str:
    """Turn a CrewAI step object into a short message for the UI."""
    tool = getattr(step, "tool", None)
    if tool:
        key = str(tool).strip().lower().replace(" ", "_")
        return TOOL_LABELS.get(key, f"Using tool: {tool}")
    if hasattr(step, "output"):
        return "Writing the final answer"
    return "Thinking..."


def _make_callbacks(on_progress, explained: bool) -> dict:
    """Build step/task callbacks. They never raise, so they cannot break the run."""
    if on_progress is None:
        return {}

    done = {"tasks": 0}

    def step_cb(step):
        try:
            on_progress(_describe_step(step))
        except Exception:
            pass

    def task_cb(output):
        try:
            done["tasks"] += 1
            if done["tasks"] == 1 and explained:
                on_progress("Agent 1 finished. Agent 2 is now writing explanations and fixes")
            else:
                on_progress("All agents finished")
        except Exception:
            pass

    return {"step_callback": step_cb, "task_callback": task_cb}


def build_crew(explain: bool = True, on_progress=None):
    llm = get_llm()

    analyzer = build_analyzer(llm)
    analysis_task = build_analysis_task(analyzer)

    agents = [analyzer]
    tasks = [analysis_task]
    explained = False

    if explain and HAS_EXPLAINER:
        explainer = build_explainer(llm)
        explanation_task = build_explanation_task(explainer)
        explanation_task.context = [analysis_task]   # Agent 2 reads Agent 1 output
        agents.append(explainer)
        tasks.append(explanation_task)
        explained = True

    crew = Crew(
        agents=agents,
        tasks=tasks,
        process=Process.sequential,
        verbose=True,
        **_make_callbacks(on_progress, explained),
    )
    return crew, analysis_task, explained


def _parse_findings(raw_analysis: str):
    """Validate Agent 1 output. Returns (findings, error_message)."""
    try:
        report = AnalysisReport(**json.loads(_clean_json(raw_analysis)))
        return [f.model_dump() for f in report.findings], None
    except Exception as e:
        return [], f"Agent 1 output was not valid: {e}"

def _apply_guardrail(findings: list, file_path: str) -> list:
    """Tool results beat the LLM: a syntax or runtime error found by the
    Runtime Checker always gets the right category."""

    checks = check_file(file_path)
    if "error" in checks:
        return findings

    syntax = checks.get("syntax") or {}
    runtime = checks.get("runtime") or {}

    if syntax.get("ok") is False:
        category, line, message = "syntax", syntax.get("line"), syntax.get("message", "")
    elif runtime.get("ok") is False:
        category, line, message = "runtime", runtime.get("line"), runtime.get("message", "")
    else:
        return findings

    # 1) Relabel the finding that covers the error line
    if line is not None:
        for f in findings:
            if f["line_start"] - 1 <= line <= f["line_end"] + 1:
                f["category"] = category
                return findings

    # 2) The LLM missed it completely: add the finding ourselves
    findings.insert(0, {
        "bug_id": f"BUG-{len(findings) + 1:03d}",
        "file": os.path.basename(file_path),
        "function": "<module>",
        "line_start": line or 1,
        "line_end": line or 1,
        "category": category,
        "evidence": message[:60],
        "risk_score": 70,
        "confidence": "high",
        "expected": "",
        "actual": "",
    })
    return findings
def run_analysis(file_path: str, intent: str = "", explain: bool = True,on_progress=None) -> dict:
    """Run the crew on one file.

    explain=False skips Agent 2 (used by evaluate.py, which scores Agent 1 only).
    """
    file_path = os.path.abspath(file_path)
    intent = intent.strip() or "Not provided"

    findings, parse_error, raw_analysis = [], None, ""
    result, explained = None, False

    for attempt in range(1, MAX_ATTEMPTS + 1):
        if on_progress:
            on_progress("Agent 1 (Bug Analyzer) started" if attempt == 1
        else "Agent 1 output was invalid, trying once more")
        crew, analysis_task, explained = build_crew(explain, on_progress)
        result = crew.kickoff(inputs={"file_path": file_path, "intent": intent})

        raw_analysis = analysis_task.output.raw if analysis_task.output else ""
        findings, parse_error = _parse_findings(raw_analysis)

        if parse_error is None:
            findings = _apply_guardrail(findings, file_path)
            break
        print(f"[crew] attempt {attempt}/{MAX_ATTEMPTS}: {parse_error}")

    return {
        "file": os.path.basename(file_path),
        "intent": intent,
        "findings": findings,
        "explanation": result.raw if (explained and parse_error is None) else "",
        "parse_error": parse_error,
        "raw_analysis": raw_analysis,
        "attempts": attempt,
    }