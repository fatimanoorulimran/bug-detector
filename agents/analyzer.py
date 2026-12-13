from crewai import Agent, Task

from tools.file_reader import file_reader
from tools.ast_parser import ast_parser
from tools.static_checker import static_checker
from tools.runtime_checker import runtime_checker
from tools.risk_scorer import risk_scorer

from schemas import AnalysisReport


def build_analyzer(llm) -> Agent:
    """Create the Bug Analyzer Agent."""

    return Agent(
        role="Senior Python Bug Analyzer",

        goal=(
            "Detect genuine syntax errors, runtime errors, logical "
            "errors and security vulnerabilities in Python code."
        ),

        backstory=(
            "You are an experienced Python code reviewer. "
            "You rely on source code, tool results and the user's "
            "stated intent. Never invent bugs, evidence, or line numbers."
        ),

        tools=[
            file_reader,
            ast_parser,
            static_checker,
            runtime_checker,
            risk_scorer
        ],

        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=8,
        max_rpm=10
    )


def build_analysis_task(agent: Agent) -> Task:
    """Create the Bug Analyzer task."""

    return Task(
        description="""
Analyze this Python file: {file_path}

USER INTENT (what the user says the code should do):
{intent}

Steps:
1. Read the source file using File Reader.
2. Run Runtime Checker. It reports syntax errors and runtime errors.
   Trust its result exactly (error type, line number).
   - If it reports a syntax error, report only that finding with
     category "syntax" and stop.
   - If it reports a runtime error (runtime ok is false), report it
     with category "runtime" and the line number it gives. Never
     label a crash as "logic".
3. Inspect the file using AST Parser.
4. Run Static Checker.
5. Read knowledge/bug_patterns.md using File Reader.
6. LOGICAL ERRORS: if the intent is NOT "Not provided":
   a. Write the expected behavior in one short sentence.
   b. Pick 2 or 3 simple inputs and work out by hand what each
      function returns. If the program prints output, compare the
      Runtime Checker stdout with the intent.
   c. If the real result differs from the intent, report a logic
      finding. Put the expected result in "expected" and the real
      result in "actual".
   d. If the code matches the intent, report no logic finding.
   If the intent is "Not provided", skip this step.
7. Remove duplicates and select up to 6 important findings.
8. Use exact line numbers and function names. Never invent them.
9. Assign unique IDs: BUG-001, BUG-002, etc.
10. Use only these categories:
    syntax, runtime, logic, security, performance,
    resource_leak, error_handling.
11. Call Risk Scorer exactly once for all selected findings.
12. Pass a JSON list with severity, complexity,
    exposure, and code_length (integers from 1 to 10).
13. Use the returned risk scores. Do not calculate scores yourself.
14. Sort findings by risk_score, highest first.
15. Keep evidence under 8 words.
16. "expected" and "actual" must be under 12 words each.
    Use empty strings "" for non-logic findings.
17. Confidence must be low, medium, or high.

Return ONLY valid JSON in this exact structure:

{
  "findings": [
    {
      "bug_id": "BUG-001",
      "file": "filename.py",
      "function": "function_name",
      "line_start": 1,
      "line_end": 1,
      "category": "logic",
      "evidence": "Short evidence",
      "risk_score": 75,
      "confidence": "high",
      "expected": "add(2,3) returns 5",
      "actual": "add(2,3) returns -1"
    }
  ]
}

Do not use Markdown code fences.
If no bugs are found, return {"findings": []}.
""",

        expected_output=(
            "A valid JSON object containing a findings list. "
            "Each finding must include all required fields."
        ),

        agent=agent
    )