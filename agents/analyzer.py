
from crewai import Agent, Task

from tools.file_reader import file_reader
from tools.ast_parser import ast_parser
from tools.static_checker import static_checker
from tools.risk_scorer import risk_scorer

from schemas import AnalysisReport


def build_analyzer(llm) -> Agent:
    """Create the Bug Analyzer Agent."""

    return Agent(
        role="Senior Python Bug Analyzer",

        goal=(
            "Detect genuine Python bugs and security "
            "vulnerabilities using analysis tools."
        ),

        backstory=(
            "You are an experienced Python code reviewer. "
            "You rely on source code and tool results. "
            "Never invent bugs, evidence, or line numbers."
        ),

        tools=[
            file_reader,
            ast_parser,
            static_checker,
            risk_scorer
        ],

        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=6,
        max_rpm=1
    )


def build_analysis_task(agent: Agent) -> Task:
    """Create the Bug Analyzer task."""

    return Task(
        description="""
Analyze this Python file: {file_path}

1. Read the source file using File Reader.
2. Inspect it using AST Parser.
3. Run Static Checker.
4. Read knowledge/bug_patterns.md.
5. Identify genuine bugs and remove duplicates.
6. Select up to 5 important findings.
7. Use exact line numbers and function names.
8. Assign unique IDs: BUG-001, BUG-002, etc.
9. Use only these categories:
   security, logic, performance,
   resource_leak, error_handling.
10. Call Risk Scorer exactly once for all selected findings.
11. Pass a JSON list with severity, complexity,
    exposure, and code_length (integers from 1 to 10).
12. Use the returned risk scores. Do not calculate scores yourself.
13. Sort findings by risk_score, highest first.
14. Keep evidence under 8 words.
15. Confidence must be low, medium, or high.

Return ONLY valid JSON in this exact structure:

{
  "findings": [
    {
      "bug_id": "BUG-001",
      "file": "filename.py",
      "function": "function_name",
      "line_start": 1,
      "line_end": 1,
      "category": "security",
      "evidence": "Short evidence",
      "risk_score": 75,
      "confidence": "high"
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