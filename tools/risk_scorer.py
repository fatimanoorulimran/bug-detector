
from crewai.tools import tool


@tool("Risk Scorer")
def risk_scorer(
    severity: int,
    complexity: int,
    exposure: int,
    code_length: int
) -> int:
    """
    Calculate bug risk score from 0 to 100.

    All inputs must use a scale from 1 to 10.
    Higher values mean higher risk.
    """

    def normalize(value):
        value = max(1, min(10, value))
        return value * 10

    severity = normalize(severity)
    complexity = normalize(complexity)
    exposure = normalize(exposure)
    code_length = normalize(code_length)

    score = (
        0.50 * severity
        + 0.20 * complexity
        + 0.20 * exposure
        + 0.10 * code_length
    )

    return round(score)
