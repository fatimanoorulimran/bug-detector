
from typing import List, Literal
from pydantic import BaseModel, Field


class BugFinding(BaseModel):
    bug_id: str
    file: str
    function: str
    line_start: int
    line_end: int

    category: Literal[
        "security",
        "logic",
        "performance",
        "resource_leak",
        "error_handling"
    ]

    evidence: str
    risk_score: int = Field(ge=0, le=100)
    confidence: Literal["low", "medium", "high"]


class AnalysisReport(BaseModel):
    findings: List[BugFinding] = Field(default_factory=list)
