import json
from crewai.tools import tool


@tool("Risk Scorer")
def risk_scorer(findings_json: str) -> str:
    """
    Calculate risk scores for multiple bugs in one call.

    Input must be a JSON list. Each item must contain:
    severity, complexity, exposure, code_length.
    Each value must be an integer from 1 to 10.

    Returns a JSON list containing one risk score per finding.
    """

    try:
        findings = json.loads(findings_json)

        if not isinstance(findings, list):
            return json.dumps({"error": "Input must be a JSON list."})

        results = []

        for index, finding in enumerate(findings):
            values = [
                finding["severity"],
                finding["complexity"],
                finding["exposure"],
                finding["code_length"]
            ]

            if any(not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= 10 for v in values):
                return json.dumps({
                    "error": f"Invalid score input at item {index}. Values must be integers from 1 to 10."
                })

            severity, complexity, exposure, code_length = [
                value * 10 for value in values
            ]

            score = round(
                0.50 * severity
                + 0.20 * complexity
                + 0.20 * exposure
                + 0.10 * code_length
            )

            results.append({
                "index": index,
                "risk_score": score
            })

        return json.dumps(results)

    except (json.JSONDecodeError, KeyError, TypeError) as e:
        return json.dumps({"error": str(e)})