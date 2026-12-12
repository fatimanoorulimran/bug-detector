
from crewai import Agent, Task

from tools.file_reader import file_reader
from tools.ast_parser import ast_parser
from tools.static_checker import static_checker
from tools.risk_scorer import risk_scorer


def build_analyzer(llm) -> Agent:
    """Create the Bug Analyzer Agent."""

    return Agent(
        role="Senior Python Bug Analyzer",
        goal=(
            "Analyze Python source code, detect real bugs and security "
            "vulnerabilities, and produce accurate structured findings."
        ),
        backstory=(
            "You are an experienced Python code reviewer and security "
            "analyst. You use static analysis, AST inspection, and "
            "bug patterns to identify genuine issues."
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
        max_iter=10
    )


def build_analysis_task(agent: Agent) -> Task:
    """Create the Bug Analyzer task."""

    return Task(
        description="""
Analyze the Python file provided by the user.

Follow these steps:
1. Read the source file using File Reader.
2. Inspect its structure and risky code using AST Parser.
3. Run Bandit, Pylint, and Flake8 using Static Checker.
4. Consult knowledge/bug_patterns.md for known bug patterns.
5. Identify genuine bugs and security vulnerabilities.
6. Assign each finding a unique ID: BUG-001, BUG-002, etc.
7. Calculate risk scores using the Risk Scorer.
8. Use values from 0 to 100 for risk scoring inputs.
9. Return no more than 15 findings.
10. Do not invent file names, function names, or line numbers.
11. Ignore style-only issues.

Use these categories:
security, logic, performance, resource_leak, error_handling.

For every finding include:
bug_id, file, function, line_start, line_end,
category, evidence, risk_score, confidence.

Sort findings by risk_score from highest to lowest.

Target Python file: {file_path}
""",
        expected_output=(
            "Return valid JSON with a findings array. "
            "Each finding must contain bug_id, file, function, "
            "line_start, line_end, category, evidence, "
            "risk_score, and confidence. "
            "Return only JSON, with no markdown."
        ),
        agent=agent
    )
