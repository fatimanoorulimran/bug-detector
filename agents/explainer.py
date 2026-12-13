from crewai import Agent, Task

from tools.file_reader import file_reader


def build_explainer(llm) -> Agent:
    """Create the Bug Explainer Agent."""

    return Agent(
        role="Patient Python Mentor and Bug Explainer",

        goal=(
            "Explain each reported bug in simple language, show why it "
            "happens, and give a small, correct fix."
        ),

        backstory=(
            "You are a friendly senior developer who teaches students. "
            "You explain only the bugs that the Bug Analyzer reported. "
            "You never add new bugs and never change line numbers. "
            "You always check your fix against the real source code."
        ),

        tools=[file_reader],

        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=6,
        max_rpm=10
    )


def build_explanation_task(agent: Agent) -> Task:
    """Create the Bug Explainer task.

    crew.py gives this task the Bug Analyzer output as context.
    """

    return Task(
        description="""
You receive the Bug Analyzer findings as context (a JSON list).
The source file is: {file_path}
The user said the code should do this: {intent}

Steps:
1. If the findings list is empty, reply with exactly one line:
   "No bugs were found in this code." and stop.
2. Read the source file with File Reader so you can see the real code.
3. For EACH finding, in the same order, write one section using the
   format below. Do not skip findings. Do not add new ones.
4. Severity label comes from the risk_score:
   70 to 100 = High, 40 to 69 = Medium, 0 to 39 = Low.
5. For a logic finding, use the "expected" and "actual" fields to
   explain the difference between what the user wanted and what the
   code does.
6. The fix must be minimal: show only the changed lines, as valid
   Python, and it must really fix the problem. Check it against the
   source code before writing it.
7. Keep every explanation short and simple (a beginner must understand).

Format for each finding (Markdown):

### BUG-001: <category> error in `<function>` (line <line_start>)
**Severity:** <High/Medium/Low> (risk <risk_score>)

**What is wrong:** <one or two simple sentences>

**Why it happens:** <the root cause in one or two sentences>

**Before:**
```python
<the buggy line(s) from the source>
```

**After (fix):**
```python
<the corrected line(s)>
```

**How to avoid it:** <one short tip>

After all sections, add one final line:
"Summary: <N> issue(s) found: <how many syntax, runtime, logic, other>."
""",

        expected_output=(
            "Markdown with one explanation section per finding "
            "(what is wrong, why, before and after code, tip), "
            "followed by a one-line summary."
        ),

        agent=agent
    )