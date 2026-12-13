from typing import List, Literal
from pydantic import BaseModel, Field


class BugFinding(BaseModel):
    bug_id: str                      # e.g. "BUG-001", unique per run
    file: str
    function: str                    # "module-level" if not inside a function
    line_start: int
    line_end: int

    category: Literal[
        "syntax",
        "runtime",
        "logic",
        "security",
        "performance",
        "resource_leak",
        "error_handling"
    ]

    evidence: str                    # tool message or reasoning that flagged it
    risk_score: int = Field(ge=0, le=100)
    confidence: Literal["low", "medium", "high"]

    # Used for logic errors: what the user wanted vs what the code does
    expected: str = ""
    actual: str = ""


class AnalysisReport(BaseModel):     # Agent 1 output (task 1)
    findings: List[BugFinding] = Field(default_factory=list)   # highest risk first


class BugExplanation(BaseModel):
    bug_id: str                      # must match a BugFinding.bug_id
    root_cause: str
    plain_explanation: str
    severity: Literal["low", "medium", "high", "critical"]
    severity_reason: str
    original_snippet: str
    fixed_snippet: str               # "" allowed only if is_false_positive
    why_fix_works: str
    is_false_positive: bool = False  # Agent 2 may reject a wrong finding


class ExplanationReport(BaseModel):  # Agent 2 output (task 2)
    explanations: List[BugExplanation]